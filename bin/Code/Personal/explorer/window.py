"""Ventana Importar -> Explorador de Lichess."""
import os
import threading

from PySide6 import QtCore, QtWidgets

from Code.Personal.explorer import builder, client, engine
from Code.QT import Iconos, QTMessages

TITLE = "Explorador de Lichess"
RATINGS = (("1000-1400", "1000,1200"), ("1200-1600", "1200,1400"), ("1600-2000", "1600,1800"), ("2000+", "2000,2200,2500"))
SPEEDS = (("Rápidas y clásicas", "rapid,classical"), ("Blitz y rápidas", "blitz,rapid"), ("Blitz", "blitz"))


class WExplorer(QtWidgets.QDialog):
    def __init__(self, owner, configuration, game):
        super().__init__(owner)
        self.setWindowTitle(TITLE)
        self.setWindowIcon(Iconos.Lichess())
        self.setMinimumWidth(460)
        self.folder = os.path.dirname(configuration.paths.path_in_userdata("Personal/x"))
        os.makedirs(self.folder, exist_ok=True)
        self.configuration = configuration
        self.base_uci = game.pv().split()
        self.lines = []
        self.thread = None
        self.stop = threading.Event()
        self.status_text = ""
        self.error = ""

        self.token = QtWidgets.QLineEdit(self._read_token())
        self.token.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        self.color = self._combo((("Blancas", True), ("Negras", False)))
        self.rating = self._combo(RATINGS)
        self.speed = self._combo(SPEEDS)
        self.max_move = self._spin(3, 25, 8)
        self.percent = self._spin(1, 50, 8)
        self.positions = self._spin(10, 400, 60)
        self.use_engine = QtWidgets.QCheckBox("Elegir y ordenar con el motor local (más lento)")
        self.use_engine.setChecked(True)

        form = QtWidgets.QFormLayout(self)
        form.addRow("Token de Lichess", self.token)
        form.addRow("Juego con", self.color)
        form.addRow("Nivel de los rivales", self.rating)
        form.addRow("Ritmo", self.speed)
        form.addRow("Hasta la jugada", self.max_move)
        form.addRow("Respuesta rival mínima (%)", self.percent)
        form.addRow("Máximo de posiciones", self.positions)
        form.addRow(self.use_engine)
        self.status = QtWidgets.QLabel("")
        self.status.setWordWrap(True)
        form.addRow(self.status)
        self.button_ok = QtWidgets.QPushButton(Iconos.Lichess(), "Crear líneas")
        button_cancel = QtWidgets.QPushButton(Iconos.Cancelar(), "Cancelar")
        self.button_ok.clicked.connect(self.start)
        button_cancel.clicked.connect(self.reject)
        buttons = QtWidgets.QHBoxLayout()
        buttons.addWidget(self.button_ok)
        buttons.addWidget(button_cancel)
        form.addRow(buttons)

        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.poll)

    @staticmethod
    def _combo(options):
        combo = QtWidgets.QComboBox()
        for label, value in options:
            combo.addItem(label, value)
        return combo

    @staticmethod
    def _spin(minimum, maximum, value):
        spin = QtWidgets.QSpinBox()
        spin.setRange(minimum, maximum)
        spin.setValue(value)
        return spin

    def _token_file(self):
        return os.path.join(self.folder, "lichess_token.txt")

    def _read_token(self):
        try:
            with open(self._token_file(), encoding="utf-8") as f:
                return f.read().strip()
        except OSError:
            return ""

    def start(self):
        token = self.token.text().strip()
        if not token:
            self.status.setText("Escribe tu token de Lichess.")
            return
        with open(self._token_file(), "w", encoding="utf-8") as f:
            f.write(token)
        engine_path = ""
        if self.use_engine.isChecked():
            conf = self.configuration.engines.search("stockfish")
            if conf is not None and os.path.isfile(conf.path_exe):
                engine_path = os.path.abspath(conf.path_exe)
        params = (
            token,
            self.rating.currentData(),
            self.speed.currentData(),
            self.color.currentData(),
            self.max_move.value(),
            self.percent.value(),
            self.positions.value(),
            engine_path,
        )
        self.button_ok.setEnabled(False)
        self.error = ""
        self.stop.clear()
        self.status_text = "Consultando..."
        self.thread = threading.Thread(target=self.work, args=params, daemon=True)
        self.thread.start()
        self.timer.start(200)

    def work(self, token, ratings, speeds, i_am_white, max_move, percent, positions, engine_path):
        """En segundo plano: no toca ningún elemento de la ventana."""
        lichess = evaluator = None
        try:
            lichess = client.Client(
                os.path.join(self.folder, "explorer.sqlite"),
                token,
                ratings,
                speeds,
                cancelled=self.stop.is_set,
                notify=lambda text: setattr(self, "status_text", text),
            )
            if engine_path:
                evaluator = engine.Evaluator(engine_path, i_am_white)

            def progress(done, total):
                if self.stop.is_set():
                    raise client.Cancelled
                self.status_text = f"Posiciones revisadas: {done} de un máximo de {total}"

            self.lines = builder.build(
                lichess, self.base_uci, i_am_white, max_move, percent, positions, evaluator, progress
            )
        except client.Cancelled:
            pass
        except Exception as error:  # un fallo aquí no debe cerrar el programa
            self.error = str(error) or type(error).__name__
        finally:
            if evaluator:
                evaluator.close()
            if lichess:
                lichess.close()

    def poll(self):
        self.status.setText(self.status_text)
        if self.thread.is_alive():
            return
        self.timer.stop()
        self.button_ok.setEnabled(True)
        if self.error:
            self.status.setText(self.error)
        elif not self.lines:
            self.status.setText("No salieron líneas nuevas. Prueba con un porcentaje menor o una jugada más alta.")
        else:
            self.accept()

    def reject(self):
        self.stop.set()
        self.timer.stop()
        if self.thread:
            self.thread.join(5)
        super().reject()


def import_lines(owner, game):
    """Devuelve True si añadió líneas al editor."""
    window = WExplorer(owner, owner.configuration, game)
    if not window.exec():
        return False
    before = len(owner.dbop)
    owner.dbop.import_polyglot(window.lines)
    QTMessages.message(owner, f"Líneas creadas: {len(window.lines)}. El editor pasó de {before} a {len(owner.dbop)}.")
    return True
