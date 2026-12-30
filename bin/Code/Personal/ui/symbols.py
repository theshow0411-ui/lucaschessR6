"""Símbolos propios (PNG en MisIconos/simbolos) para puntuaciones y resultados en el tablero."""
import base64
import os

import chess
from PySide6 import QtCore, QtGui

import Code
from Code.Base.Constantes import (
    BLUNDER, GOOD_MOVE, INACCURACY, INTERESTING_MOVE, MISTAKE, NO_RATING, RESULT_DRAW, RESULT_WIN_BLACK,
    RESULT_WIN_WHITE, TERMINATION_MATE, TERMINATION_WIN_ON_TIME, VERY_GOOD_MOVE,
)
from Code.Board import BoardTypes
from Code.Openings import Opening

ONLY_MOVE = 2000
BEST_MOVE = 2001
MISS = 2002  # omisión: había una oportunidad clara y se dejó pasar

CHANCE = 200  # la mejor jugada daba al menos +2 (centipeones para quien mueve)
LOST = 200  # y la jugada hecha deja escapar al menos eso
STILL_OK = -100  # sin quedar peor: si queda perdido es un error grave, no una omisión

NAG_FILES = {
    VERY_GOOD_MOVE: "brillante", GOOD_MOVE: "buena", INTERESTING_MOVE: "interesante", INACCURACY: "dudosa",
    MISTAKE: "error", BLUNDER: "grave", 999: "excelente", 1000: "libro", 1001: "libro",
    ONLY_MOVE: "unica", BEST_MOVE: "mejor", MISS: "omision",
}


def svg_for(name):
    """El PNG envuelto en SVG, que es lo que sabe dibujar el tablero. None si no está."""
    path = Code.path_resource("..", "MisIconos", "simbolos", f"{name}.png")
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        'viewBox="0 0 50 50" width="1000" height="1000">'
        f'<image x="0" y="0" width="50" height="50" xlink:href="data:image/png;base64,{data}"/></svg>'
    )


def nag_svg(nag):
    name = NAG_FILES.get(nag)
    return svg_for(name) if name else None


def is_miss(best, played):
    return best >= CHANCE and best - played >= LOST and played >= STILL_OK


# Los mismos colores que las imágenes, para la lista de jugadas
COLORS = {
    VERY_GOOD_MOVE: "#22aea8", GOOD_MOVE: "#6a95c3", INTERESTING_MOVE: "#4e4d74",
    INACCURACY: "#d99a12", MISTAKE: "#ed882d", BLUNDER: "#d83430", MISS: "#ee4b43",
}

_gm_book = None


def is_book(move):
    """Jugada de libro: apertura conocida o jugada habitual de maestros."""
    global _gm_book
    try:
        if move.in_the_opening:
            return True
        if move.is_book is None:
            if _gm_book is None:
                _gm_book = Opening.OpeningGM()
            move.is_book = _gm_book.check_human(move.position_before.fen(), move.from_sq, move.to_sq)
        return bool(move.is_book)
    except (AttributeError, KeyError, TypeError, ValueError):
        return False


def analysis_nag(move, nag):
    """Lo que el análisis puede anotar: nada en las jugadas de libro."""
    return NO_RATING if is_book(move) else nag


def _engine_nag(move):
    mrm, pos = move.analysis
    return mrm.set_nag_color(mrm.li_rm[pos])[0]


def is_manual(move):
    """¿La valoración la pusiste tú (distinta de la del motor)?"""
    if getattr(move, "personal_manual", False):
        return True
    try:
        if not move.li_nags:
            return False
        return move.get_nag() != (_engine_nag(move) if move.analysis else NO_RATING)
    except (AttributeError, IndexError, TypeError, ValueError):
        return True


def advantage_before(move):
    """Ventaja que ya tenías antes de la jugada anterior del rival (centipeones), o None."""
    try:
        moves = move.game.li_moves
        index = next(i for i, other in enumerate(moves) if other is move)
        if index >= 1 and moves[index - 1].analysis:
            return -moves[index - 1].analysis[0].li_rm[0].centipawns_abs()
        if index >= 2 and moves[index - 2].analysis:
            mrm, pos = moves[index - 2].analysis
            return mrm.li_rm[pos].centipawns_abs()
    except (AttributeError, IndexError, StopIteration, TypeError):
        pass
    return None


def advantage_before(move):
    """Ventaja que ya tenías antes de la jugada anterior del rival (centipeones), o None."""
    try:
        moves = move.game.li_moves
        index = next(i for i, other in enumerate(moves) if other is move)
        if index >= 1 and moves[index - 1].analysis:
            return -moves[index - 1].analysis[0].li_rm[0].centipawns_abs()
        if index >= 2 and moves[index - 2].analysis:
            mrm, pos = moves[index - 2].analysis
            return mrm.li_rm[pos].centipawns_abs()
    except (AttributeError, IndexError, StopIteration, TypeError):
        pass
    return None


def _missed(move):
    """Omisión: apareció una oportunidad nueva y no la tomaste.

    Si la ventaja ya era tuya y la regalas, no es omisión: es un error del motor (?, ??).
    """
    if not move.analysis:
        return False
    mrm, pos = move.analysis
    if not is_miss(mrm.li_rm[0].centipawns_abs(), mrm.li_rm[pos].centipawns_abs()):
        return False
    before = advantage_before(move)
    return before is None or before < CHANCE


def board_nag(move, nag):
    """Qué dibujo se ve en el tablero. Manda lo que tú hayas puesto."""
    try:
        if 7 in move.li_nags and nag_svg(ONLY_MOVE):
            return ONLY_MOVE
        if is_manual(move):
            return move.get_nag()
        if is_book(move):
            return 1000
        if chess.Board(move.position_before.fen()).legal_moves.count() == 1 and nag_svg(ONLY_MOVE):
            return ONLY_MOVE
        if nag_svg(MISS) and _missed(move):
            return MISS
        if nag in (NO_RATING, 999) and move.analysis and move.analysis[1] == 0 and nag_svg(BEST_MOVE):
            return BEST_MOVE
    except (AttributeError, ValueError, TypeError, IndexError):
        pass
    return nag


def list_color(move, color_nag, color):
    """Color de la jugada en la lista, igual que su dibujo del tablero."""
    try:
        if not is_manual(move):
            if is_book(move):
                return color
            if _missed(move):
                return COLORS[MISS]
    except (AttributeError, ValueError, TypeError, IndexError):
        pass
    return COLORS.get(color_nag, color)


def result_symbols(game):
    """{casilla del rey: nombre del símbolo} para una partida terminada."""
    result = game.result
    if result not in (RESULT_WIN_WHITE, RESULT_WIN_BLACK, RESULT_DRAW):
        return {}
    position = game.last_position
    board = chess.Board(position.fen())
    white, black = board.king(chess.WHITE), board.king(chess.BLACK)
    if white is None or black is None:
        return {}
    white, black = chess.square_name(white), chess.square_name(black)
    if result == RESULT_DRAW:
        return {white: "tablas", black: "tablas"}
    winner, loser = (white, black) if result == RESULT_WIN_WHITE else (black, white)
    if game.termination == TERMINATION_MATE or board.is_checkmate():
        how = "mate"
    elif game.termination == TERMINATION_WIN_ON_TIME or "time" in str(game.get_tag("Termination")).lower():
        how = "tiempo"
    else:
        how = "abandono"
    return {winner: "victoria", loser: how}


def _draw(board, square, name):
    xml = svg_for(name)
    if not xml:
        return None
    marker = BoardTypes.Marker(dic={"xml": xml, "name": f"personal_{name}", "ordenVista": 30})
    marker.physical_pos.orden = 30
    marker.a1h8 = square + square
    marker.siMovible = False
    marker.poscelda = 1
    marker.psize = 128
    item = board.create_marker(marker)
    # No se registra como "movible": un clic en el tablero borra esos y el símbolo parpadeaba
    item.setAcceptedMouseButtons(QtCore.Qt.MouseButton.NoButton)
    animate(item)
    return item


class ResultWatcher(QtCore.QObject):
    """Mira el tablero principal: si muestra el final de una partida, dibuja los símbolos.

    Así vale para cualquier forma de terminar sin tocar cada modo de juego.
    """

    def __init__(self, parent):
        super().__init__(parent)
        self.items = []
        self.shown = None
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.check)
        self.timer.start(150)

    def check(self):
        try:
            self._check()
        except (AttributeError, RuntimeError, ValueError):
            pass  # ventanas cerrándose o modos sin partida

    def _check(self):
        manager = getattr(getattr(Code, "procesador", None), "manager", None)
        game = getattr(manager, "game", None)
        board = getattr(manager, "board", None)
        if game is None or board is None or board.last_position is None:
            return
        wanted = {}
        if len(game) and board.last_position.fen() == game.last_position.fen():
            wanted = result_symbols(game)
        alive = bool(self.items) and all(item.scene() is not None for item in self.items)
        key = (id(board), tuple(sorted(wanted.items())), board.is_white_bottom)
        if key == self.shown and (alive or not wanted):
            return
        for item in self.items:
            if item.scene() is not None:
                board.xremove_item(item)
        drawn = [_draw(board, square, name) for square, name in wanted.items()]
        self.items = [item for item in drawn if item is not None]
        self.shown = key


DURATION = 220  # milisegundos


def animate(item):
    """El símbolo crece un poco y aparece. Si algo falla, se queda quieto como antes."""
    try:
        target = item.block_data.psize
    except AttributeError:
        return
    set_area(item)
    animation = QtCore.QVariantAnimation()
    animation.setStartValue(0.0)
    animation.setEndValue(1.0)
    animation.setDuration(DURATION)
    curve = QtCore.QEasingCurve(QtCore.QEasingCurve.Type.OutBack)
    curve.setOvershoot(1.4)  # rebote muy leve
    animation.setEasingCurve(curve)

    def step(value):
        try:
            item.block_data.psize = target * (0.6 + 0.4 * value)
            item.setOpacity(max(0.0, min(1.0, value)))
            item.update()
        except RuntimeError:
            animation.stop()  # el símbolo ya no está en el tablero

    animation.valueChanged.connect(step)
    step(0.0)
    item.personal_animation = animation
    animation.start()


def set_area(item):
    """Zona que ocupa el símbolo: su casilla más un margen, para que Qt la redibuje entera."""
    board = item.board
    square = board.width_square
    row, column, _row, _column = board.a1h8_fc(item.block_data.a1h8)
    item.prepareGeometryChange()
    item.personal_rect = QtCore.QRectF(
        square * (column - 1.5), square * (row - 1.5), square * 2, square * 2
    )
    item.setAcceptedMouseButtons(QtCore.Qt.MouseButton.NoButton)  # no tapa las piezas vecinas
    item.scene().update()


MISS_TEXT = "\u2715"  # la X de la omisión en la lista


def list_marks(move, st_nags, image):
    """Lo que la lista enseña junto a la jugada, igual que el tablero."""
    try:
        if is_manual(move):
            return st_nags, image
        if is_book(move):
            image = image or ""
            if "O" not in image:
                image = "O" + image
            return set(), image
        if _missed(move):
            return {MISS_TEXT}, image
    except (AttributeError, ValueError, TypeError, IndexError):
        pass
    return st_nags, image


_book_icon = None


def draw_indicator(painter, pixmaps, key, height):
    """Dibuja el indicador de la izquierda; el de libro usa tu imagen."""
    global _book_icon
    if "O" in key and _book_icon is None:
        path = Code.path_resource("..", "MisIconos", "simbolos", "libro.png")
        _book_icon = QtGui.QPixmap()
        if os.path.isfile(path):
            _book_icon = QtGui.QPixmap(path).scaled(
                17, 17, QtCore.Qt.AspectRatioMode.KeepAspectRatio, QtCore.Qt.TransformationMode.SmoothTransformation
            )
    if "O" in key and not _book_icon.isNull():
        painter.drawPixmap(1, 2, _book_icon)
        rest = key.replace("O", "")
        if rest and rest in pixmaps:
            painter.drawPixmap(2, height - pixmaps[rest].height() - 1, pixmaps[rest])
    else:
        painter.drawPixmap(0, 0, pixmaps[key])


MISS_TEXT = "\u2715"  # la X de la omisión en la lista


def list_marks(move, st_nags, image):
    """Lo que la lista enseña junto a la jugada, igual que el tablero."""
    try:
        if is_manual(move):
            return st_nags, image
        if is_book(move):
            image = image or ""
            if "O" not in image:
                image = "O" + image
            return set(), image
        if _missed(move):
            return {MISS_TEXT}, image
    except (AttributeError, ValueError, TypeError, IndexError):
        pass
    return st_nags, image


_book_icon = None


def draw_indicator(painter, pixmaps, key, height):
    """Dibuja el indicador de la izquierda; el de libro usa tu imagen."""
    global _book_icon
    if "O" in key and _book_icon is None:
        path = Code.path_resource("..", "MisIconos", "simbolos", "libro.png")
        _book_icon = QtGui.QPixmap()
        if os.path.isfile(path):
            _book_icon = QtGui.QPixmap(path).scaled(
                17, 17, QtCore.Qt.AspectRatioMode.KeepAspectRatio, QtCore.Qt.TransformationMode.SmoothTransformation
            )
    if "O" in key and not _book_icon.isNull():
        painter.drawPixmap(1, 2, _book_icon)
        rest = key.replace("O", "")
        if rest and rest in pixmaps:
            painter.drawPixmap(2, height - pixmaps[rest].height() - 1, pixmaps[rest])
    else:
        painter.drawPixmap(0, 0, pixmaps[key])
