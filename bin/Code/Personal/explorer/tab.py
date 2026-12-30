"""Pestaña Explorador del editor de líneas de apertura."""
import json
import os
import queue
import threading

import chess
import chess.engine
import FasterCode
from PySide6 import QtCore, QtGui, QtWidgets

from Code.Base import Game
from Code.Personal.explorer import client, engine, marks
from Code.Personal.ui import theme
from Code.QT import Iconos

FILTERS = (
    ("1000-1400", "1000,1200"),
    ("1200-1600", "1200,1400"),
    ("1600-2000", "1600,1800"),
    ("2000+", "2000,2200,2500"),
    ("Maestros", "masters"),
)
SPEEDS = (("Rápidas y clásicas", "rapid,classical"), ("Blitz y rápidas", "blitz,rapid"), ("Blitz", "blitz"))
ENGINE_SECONDS = 1.5
BAR_ROLE = QtCore.Qt.ItemDataRole.UserRole + 1


LIGHT = {
    "#221f1c": "#f3eee2", "#2b2824": "#e6dfcf", "#33302c": "#e2d9c6", "#35312c": "#d8ceb9",
    "#45403a": "#c9bea5", "#4a453e": "#c5b99f", "#f0e9da": "#24211e", "#a8a196": "#5f584e",
    "#8b857b": "#6b6459", "#7d776e": "#6b6459", "#e3b341": "#9a6a12", "#8fbc6a": "#4d7c2a",
    "#6fb3d2": "#2f7fa3",
}


def themed(color):
    """Los colores están pensados en oscuro; en un estilo claro se cambian por su pareja."""
    return color if theme.is_dark() else LIGHT.get(color, color)


def themed_css(css):
    for dark, light in LIGHT.items():
        css = css if theme.is_dark() else css.replace(dark, "@" + light[1:])
    return css.replace("@", "#")


def short_number(number):
    if number >= 1_000_000:
        return f"{number / 1_000_000:.1f}M"
    if number >= 1_000:
        return f"{number / 1_000:.1f}K"
    return str(number)


class RowDelegate(QtWidgets.QStyledItemDelegate):
    """Una fila: jugada, marcas, barra de resultados, frecuencia y partidas."""

    def sizeHint(self, option, index):
        row = index.data(BAR_ROLE)
        return QtCore.QSize(500, 28 if row and "header" in row else 40)

    def paint(self, painter, option, index):
        row = index.data(BAR_ROLE)
        if not row:
            return
        rect = option.rect
        flag = QtCore.Qt.AlignmentFlag
        painter.save()
        if "header" in row:
            font = QtGui.QFont(option.font)
            font.setPointSize(9)
            font.setBold(True)
            painter.setFont(font)
            painter.setPen(QtGui.QColor(themed("#8fbc6a" if row["header"] == "TU RESPUESTA" else "#8b857b")))
            painter.drawText(rect.adjusted(8, 0, 0, -3), flag.AlignBottom | flag.AlignLeft, row["header"])
            painter.restore()
            return
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        state = QtWidgets.QStyle.StateFlag
        if option.state & (state.State_MouseOver | state.State_Selected):
            painter.fillRect(rect, QtGui.QColor(themed("#33302c")))
        font = QtGui.QFont(option.font)

        def size(points, bold=False):
            font.setPointSize(points)
            font.setBold(bold)
            painter.setFont(font)

        def text(x, width, value, color, align=flag.AlignLeft):
            painter.setPen(QtGui.QColor(themed(color)))
            painter.drawText(QtCore.QRect(x, rect.y(), width, rect.height()), flag.AlignVCenter | align, value)

        x = rect.x() + 8
        size(10)
        text(x, 36, row["prefix"], "#8b857b")
        size(13, True)
        text(x + 38, 70, row["san"], "#f0e9da")
        size(11)
        if row["star"]:
            text(x + 108, 18, "★", "#e3b341")
        if row["diamond"]:
            text(x + 128, 18, "◆", "#8fbc6a")
        start = x + 156
        width_bar = max(140, min(300, rect.width() - 400))
        height = 22
        top = rect.y() + (rect.height() - height) // 2
        if row["white"] is None:
            size(9)
            text(start, width_bar, "fuera de Lichess", "#8b857b")
        else:
            painter.save()
            clip = QtGui.QPainterPath()
            clip.addRoundedRect(QtCore.QRectF(start, top, width_bar, height), 4, 4)
            painter.setClipPath(clip)
            size(9, True)
            position = start
            parts = (("white", "#e6dcc5", "#24211e"), ("draws", "#6d6962", "#f0e9da"), ("black", "#141311", "#e6dcc5"))
            for number, (key, back, front) in enumerate(parts):
                width = start + width_bar - position if number == 2 else round(width_bar * row[key])
                part = QtCore.QRect(position, top, width, height)
                painter.fillRect(part, QtGui.QColor(back))
                if width > 26:
                    painter.setPen(QtGui.QColor(front))
                    painter.drawText(part, flag.AlignCenter, f"{row[key] * 100:.0f}")
                position += width
            painter.restore()

        freq = start + width_bar + 14
        middle = rect.y() + rect.height() // 2 - 3
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(QtGui.QColor(themed("#45403a")))
        painter.drawRoundedRect(freq, middle, 46, 6, 3, 3)
        painter.setBrush(QtGui.QColor(themed("#6fb3d2")))
        painter.drawRoundedRect(freq, middle, max(6, round(46 * row["share"])), 6, 3, 3)
        size(10)
        text(freq + 54, 56, short_number(row["games"]), "#a8a196", flag.AlignRight)
        status = freq + 122
        if row["count"]:
            size(11, True)
            text(status, 46, f"{row['count']} ✓", "#8fbc6a")
        elif row["danger"]:
            size(11)
            text(status, 46, "⚠", "#e3b341")
        painter.setPen(QtGui.QColor(themed("#35312c")))
        painter.drawLine(rect.bottomLeft(), rect.bottomRight())
        painter.restore()


STYLE = """
#explorer { background: #221f1c; }
#explorer QLabel { color: #a8a196; background: transparent; }
#explorer QLabel#opening { color: #f0e9da; font-size: 15pt; font-weight: bold; }
#explorer QLabel#caption { color: #7d776e; font-size: 9pt; font-weight: bold; }
#explorer QPushButton { color: #a8a196; background: #2b2824; border: 1px solid #45403a;
    border-radius: 6px; padding: 5px 10px; }
#explorer QPushButton:hover { color: #f0e9da; }
#explorer QPushButton:checked { color: #f0e9da; background: #4a453e; font-weight: bold; }
#explorer QComboBox { color: #f0e9da; background: #2b2824; border: 1px solid #45403a;
    border-radius: 6px; padding: 4px 8px; }
#explorer QComboBox QAbstractItemView { color: #f0e9da; background: #2b2824; }
#explorer QTreeWidget { background: #221f1c; border: none; outline: none; }
"""


class Worker(threading.Thread):
    """Un solo hilo: atiende la última posición pedida. No toca la ventana."""

    def __init__(self, folder, engine_path):
        super().__init__(daemon=True)
        self.folder = folder
        self.engine_path = engine_path
        self.pending = None
        self.sequence = 0
        self.wake = threading.Event()
        self.quit = threading.Event()
        self.results = queue.Queue()

    def ask(self, fen, choice, speeds, token):
        self.sequence += 1
        self.pending = (self.sequence, fen, choice, speeds, token)
        self.wake.set()
        return self.sequence

    def stop(self):
        self.quit.set()
        self.wake.set()

    def run(self):
        evaluator = None
        try:
            while True:
                self.wake.wait()
                self.wake.clear()
                if self.quit.is_set():
                    return
                number, fen, choice, speeds, token = self.pending

                def stale():
                    return self.quit.is_set() or number != self.sequence

                lichess = None
                try:
                    lichess = client.Client(
                        os.path.join(self.folder, "explorer.sqlite"),
                        token,
                        choice,
                        speeds,
                        cancelled=stale,
                        notify=lambda text: self.results.put((number, "status", text)),
                    )
                    masters = lichess.moves(fen, masters=True)
                    moves = masters if choice == "masters" else lichess.moves(fen)
                    self.results.put((number, "rows", marks.rows(fen, moves, masters)))
                    if self.engine_path and not stale():
                        if evaluator is None:
                            evaluator = engine.Evaluator(self.engine_path, True)
                        self.results.put((number, "engine", self.analyse(evaluator, fen)))
                except client.Cancelled:
                    pass
                except Exception as error:  # un fallo aquí no debe cerrar el programa
                    self.results.put((number, "status", str(error) or type(error).__name__))
                finally:
                    if lichess:
                        lichess.close()
        finally:
            if evaluator:
                evaluator.close()

    @staticmethod
    def analyse(evaluator, fen):
        board = chess.Board(fen)
        limit = chess.engine.Limit(time=ENGINE_SECONDS)
        infos = evaluator.engine.analyse(board, limit, multipv=8)
        scores = {
            info["pv"][0].uci(): info["score"].pov(board.turn).score(mate_score=10000)
            for info in infos
            if info.get("pv")
        }
        return marks.engine_choices(scores)


class TabExplorer(QtWidgets.QWidget):
    def __init__(self, tabs_analysis, configuration):
        super().__init__(tabs_analysis)
        self.tabs_analysis = tabs_analysis
        self.wlines = tabs_analysis.wlines
        self.configuration = configuration
        self.folder = os.path.dirname(configuration.paths.path_in_userdata("Personal/x"))
        os.makedirs(self.folder, exist_ok=True)
        self.worker = None
        self.number = 0
        self.fen = None
        self.pv = []
        self.rows = []

        self.setObjectName("explorer")
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(themed_css(STYLE))

        self.lb_opening = QtWidgets.QLabel("Posición inicial")
        self.lb_opening.setObjectName("opening")
        self.lb_moves = QtWidgets.QLabel("")
        self.lb_moves.setWordWrap(True)
        caption = QtWidgets.QLabel("EXPLORADOR")
        caption.setObjectName("caption")

        self.sides = QtWidgets.QButtonGroup(self)
        side_bar = QtWidgets.QHBoxLayout()
        side_bar.setSpacing(4)
        side_bar.addWidget(QtWidgets.QLabel("Juego con:"))
        for number, label in enumerate(("Blancas", "Negras")):
            button = QtWidgets.QPushButton(label)
            button.setCheckable(True)
            self.sides.addButton(button, number)
            side_bar.addWidget(button)
        self.sides.button(self._read_sides().get(self._opening_key(), 0)).setChecked(True)
        side_bar.addStretch()

        self.filters = QtWidgets.QButtonGroup(self)
        top = QtWidgets.QHBoxLayout()
        top.setSpacing(4)
        top.addWidget(caption)
        top.addStretch()
        for number, (label, _value) in enumerate(FILTERS):
            button = QtWidgets.QPushButton(label)
            button.setCheckable(True)
            button.setChecked(number == 2)
            self.filters.addButton(button, number)
            top.addWidget(button)
        self.cb_speed = self._combo(SPEEDS, 0)
        top.addWidget(self.cb_speed)

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(0)
        self.tree.setMouseTracking(True)
        self.tree.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.tree.setItemDelegate(RowDelegate(self.tree))
        self.tree.itemClicked.connect(self.clicked_move)

        self.status = QtWidgets.QLabel("")
        self.status.setWordWrap(True)
        legend = QtWidgets.QLabel("★ maestros  ◆ motor  ✓ líneas preparadas  ⚠ frecuente sin respuesta · clic: añadir")
        legend.setWordWrap(True)
        button_lichess = QtWidgets.QPushButton("Lichess ↗")
        button_lichess.clicked.connect(self.open_lichess)
        button_token = QtWidgets.QPushButton("Token")
        button_token.clicked.connect(self.change_token)
        bottom = QtWidgets.QHBoxLayout()
        bottom.addWidget(legend, 1)
        bottom.addWidget(button_lichess)
        bottom.addWidget(button_token)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.addWidget(self.lb_opening)
        layout.addWidget(self.lb_moves)
        layout.addLayout(side_bar)
        layout.addLayout(top)
        layout.addWidget(self.status)
        layout.addWidget(self.tree)
        layout.addLayout(bottom)

        self.filters.idClicked.connect(self.refresh)
        self.sides.idClicked.connect(self.change_side)
        self.cb_speed.currentIndexChanged.connect(self.refresh)
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.delay = QtCore.QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.timeout.connect(self.refresh)

    # El contenedor de pestañas llama a estos métodos en todas las suyas
    def set_data(self, position, pv):
        pass

    def start(self):
        pass

    def stop(self):
        pass

    @staticmethod
    def _combo(options, current):
        combo = QtWidgets.QComboBox()
        for label, value in options:
            combo.addItem(label, value)
        combo.setCurrentIndex(current)
        return combo

    def _opening_key(self):
        return os.path.basename(str(getattr(self.wlines.dbop, "path_file", "")))

    def _read_sides(self):
        try:
            with open(os.path.join(self.folder, "colores.json"), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def change_side(self, number):
        """El color se recuerda para cada apertura."""
        data = self._read_sides()
        data[self._opening_key()] = number
        with open(os.path.join(self.folder, "colores.json"), "w", encoding="utf-8") as f:
            json.dump(data, f)
        self.update_status()

    def my_turn(self):
        white_to_move = len(self.pv) % 2 == 0
        return white_to_move == (self.sides.checkedId() == 0)

    def update_status(self):
        """Recalcula qué está preparado en tus líneas y vuelve a armar la lista."""
        if not self.rows:
            return
        mine = self.my_turn()
        xpvs = self.wlines.dbop.li_xpv
        for row in self.rows:
            xpv = FasterCode.pv_xpv(" ".join(self.pv + [row["uci"]]))
            count = marks.prepared_lines(xpvs, xpv, mine)
            # En tu turno solo importa qué elegiste: ni cheques ni avisos
            row["chosen"] = mine and count > 0
            row["count"] = 0 if mine else count
            row["danger"] = marks.is_danger(row["count"], mine, row["share"]) if not mine else False
        self.render()

    def render(self):
        """Arriba tu respuesta (si ya elegiste); debajo, las alternativas."""
        chosen = [row for row in self.rows if row.get("chosen")]
        others = [row for row in self.rows if not row.get("chosen")]
        entries = [{"header": "TU RESPUESTA"}] + chosen + [{"header": "ALTERNATIVAS"}] + others if chosen else others
        self.tree.clear()
        for data in entries:
            item = QtWidgets.QTreeWidgetItem([""])
            item.setData(0, BAR_ROLE, data)
            if "header" in data:
                item.setFlags(QtCore.Qt.ItemFlag.ItemIsEnabled)
            self.tree.addTopLevelItem(item)
        if self.isVisible():
            self.draw_arrows(chosen + others[: max(0, 4 - len(chosen))])

    def outside_lichess(self, rows):
        """Respuestas tuyas que Lichess no lista: también deben verse arriba."""
        if not self.my_turn():
            return []
        prefix = FasterCode.pv_xpv(" ".join(self.pv)) if self.pv else ""
        known = {row["uci"] for row in rows}
        extra = []
        for line in self.wlines.dbop.li_xpv:
            if len(line) <= len(prefix) or not line.startswith(prefix):
                continue
            moves = FasterCode.xpv_pv(line).split()
            if len(moves) <= len(self.pv) or moves[len(self.pv)] in known:
                continue
            uci = moves[len(self.pv)]
            known.add(uci)
            board = chess.Board(self.fen)
            try:
                san = board.san(chess.Move.from_uci(uci))
            except ValueError:
                continue
            extra.append({"uci": uci, "san": san, "games": 0, "share": 0.0, "white": None, "star": False})
        return extra

    def choice(self):
        return FILTERS[self.filters.checkedId()][1]

    def open_lichess(self):
        if self.fen:
            url = "https://lichess.org/analysis/standard/" + self.fen.replace(" ", "_")
            QtGui.QDesktopServices.openUrl(QtCore.QUrl(url))

    def draw_arrows(self, rows):
        """Flechas doradas; cuanto más común la jugada, más visible."""
        board = self.wlines.pboard.board
        for item in list(getattr(self, "arrows", [])):
            if item in board.li_arrows:
                board.li_arrows.remove(item)
                board.xremove_item(item)
        self.arrows = []
        for row in rows:
            arrow = board.config_board.fTransicion().copia()
            arrow.a1h8 = row["uci"][:4]
            arrow.color = arrow.colorinterior = 0x8FBC6A if row.get("count") or row.get("chosen") else 0xE3B341
            arrow.opacity = 0.45 + 0.4 * row["share"]
            arrow.destino = "c"
            drawn = board.create_arrow(arrow)
            board.li_arrows.append(drawn)
            self.arrows.append(drawn)
            drawn.setAcceptedMouseButtons(QtCore.Qt.MouseButton.NoButton)  # no tapa las piezas
            drawn.show()

    def _token_file(self):
        return os.path.join(self.folder, "lichess_token.txt")

    def token(self):
        try:
            with open(self._token_file(), encoding="utf-8") as f:
                return f.read().strip()
        except OSError:
            return ""

    def change_token(self):
        text, ok = QtWidgets.QInputDialog.getText(
            self, "Lichess", "Token de Lichess:", QtWidgets.QLineEdit.EchoMode.Password
        )
        if ok and text.strip():
            with open(self._token_file(), "w", encoding="utf-8") as f:
                f.write(text.strip())
            self.refresh()

    def position_changed(self, game, njug):
        """La llama el editor cada vez que cambia la jugada que se ve en el tablero."""
        moves = game.li_moves[: max(0, njug + 1)]
        self.pv = [move.movimiento() for move in moves]
        board = chess.Board()
        for uci in self.pv:
            board.push_uci(uci)
        line = Game.Game()
        line.read_pv(" ".join(self.pv))
        line.assign_opening()
        self.lb_opening.setText(line.label_opening() or ("Sin nombre" if self.pv else "Posición inicial"))
        self.lb_moves.setText(chess.Board().variation_san([chess.Move.from_uci(uci) for uci in self.pv]))
        if board.fen() != self.fen:
            self.fen = board.fen()
            self.rows = []
            self.tree.clear()
            self.delay.start(300)  # al avanzar rápido solo se consulta la última
        else:
            self.update_status()

    def showEvent(self, event):
        super().showEvent(event)
        self.delay.start(100)

    def refresh(self):
        if not self.isVisible():
            return
        if self.fen is None:  # línea vacía: el tablero aún no avisó
            game = self.wlines.game
            self.position_changed(game, len(game) - 1)
            return
        token = self.token()
        if not token:
            self.status.setText("Pulsa Token y pega tu token de Lichess.")
            return
        if self.worker is None:
            path = ""
            conf = self.configuration.engines.search("stockfish")
            if conf is not None and os.path.isfile(conf.path_exe):
                path = os.path.abspath(conf.path_exe)
            self.worker = Worker(self.folder, path)
            self.worker.start()
        self.status.setText("Consultando Lichess...")
        self.number = self.worker.ask(self.fen, self.choice(), self.cb_speed.currentData(), token)
        self.cb_speed.setEnabled(self.choice() != "masters")
        self.timer.start(150)

    def poll(self):
        while self.worker and not self.worker.results.empty():
            number, kind, data = self.worker.results.get()
            if number != self.number:
                continue
            if kind == "status":
                self.status.setText(data)
            elif kind == "rows":
                self.fill(data)
            elif kind == "engine":
                for row in self.rows:
                    if row["uci"] in data:
                        row["diamond"] = True
                self.render()

    def items(self):
        return [self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())]

    def fill(self, rows):
        self.status.setText("" if rows else "Lichess no tiene partidas en esta posición con este filtro.")
        rows = rows + self.outside_lichess(rows)
        ply = len(self.pv)
        prefix = f"{ply // 2 + 1}." if ply % 2 == 0 else f"{ply // 2 + 1}…"
        for row in rows:
            row.update(prefix=prefix, diamond=False, count=0, danger=False, chosen=False)
        self.rows = rows
        self.tree.clear()
        self.update_status()

    def clicked_move(self, item, _column):
        """Un clic añade la jugada. Se hace después, porque al añadirla la lista cambia."""
        data = item.data(0, BAR_ROLE)
        if not data or "header" in data:
            return
        uci = data["uci"]
        QtCore.QTimer.singleShot(0, lambda: self.add_uci(uci))

    def add_uci(self, uci):
        game = Game.Game()
        game.read_pv(" ".join(self.pv + [uci]))
        if len(game) < self.wlines.num_jg_inicial + 1:
            return
        self.wlines.player_has_moved_dispatcher(game)

    def shutdown(self):
        self.timer.stop()
        self.delay.stop()
        if self.worker:
            self.worker.stop()
            self.worker.join(5)
            self.worker = None
