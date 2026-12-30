"""Claro u oscuro: colores fijos del programa e iconos que se adaptan como las letras."""
import colorsys
import os
import re

from PySide6 import QtGui, QtWidgets

import Code

DARK_MODES = ("Dark", "Moderno oscuro")
ICON_LIGHT = "#e8e0cf"  # icono negro sobre fondo oscuro
ICON_DARK = "#24211e"  # icono blanco sobre fondo claro

_NAMED = {"white": "#ffffff", "black": "#000000", "lightgray": "#d3d3d3"}
_DECLARATION = re.compile(r"(?<![-\w])(background-color|background|color)(\s*:\s*)(#[0-9a-fA-F]{6}\b|white\b|black\b|lightgray\b)")


def mode():
    configuration = getattr(Code, "configuration", None)
    return getattr(configuration, "x_style_mode", "")


def is_dark():
    return mode() in DARK_MODES


def _adapt_color(prop, value):
    hexa = _NAMED.get(value, value)
    r, g, b = (int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, lightness, s = colorsys.rgb_to_hls(r, g, b)
    if prop == "color":
        if lightness >= 0.35:
            return value
        lightness, s = min(0.92, max(0.7, 1 - lightness)), min(s, 0.5)
    else:
        if lightness <= 0.6:
            return value
        lightness, s = min(0.32, max(0.15, 1 - lightness)), min(s, 0.35)
    return "#%02x%02x%02x" % tuple(round(c * 255) for c in colorsys.hls_to_rgb(h, lightness, s))


def dark_css(css):
    """Oscurece fondos claros y aclara letras oscuras escritas dentro del código."""
    return _DECLARATION.sub(lambda m: m[1] + m[2] + _adapt_color(m[1], m[3]), css)


def _monochrome(image):
    """'black', 'white' o None si el dibujo tiene colores."""
    small = image.scaled(32, 32)
    total = black = white = 0
    for x in range(small.width()):
        for y in range(small.height()):
            color = small.pixelColor(x, y)
            if color.alpha() < 128:
                continue
            total += 1
            values = (color.red(), color.green(), color.blue())
            if max(values) - min(values) < 25:
                black += max(values) < 70
                white += min(values) > 190
    if total and black >= 0.97 * total:
        return "black"
    if total and white >= 0.97 * total:
        return "white"
    return None


def adapt_pixmap(pixmap):
    kind = _monochrome(pixmap.toImage())
    if not ((kind == "black" and is_dark()) or (kind == "white" and not is_dark())):
        return pixmap
    result = QtGui.QPixmap(pixmap)
    painter = QtGui.QPainter(result)
    painter.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(result.rect(), QtGui.QColor(ICON_LIGHT if kind == "black" else ICON_DARK))
    painter.end()
    return result


def icon_pixmap(name, original):
    """MisIconos/oscuro|claro/<nombre>.png, después MisIconos/<nombre>.png y por último el original."""
    if mode() == "By default":  # Clásico: los iconos originales del programa
        return original
    folder = "oscuro" if is_dark() else "claro"
    for parts in ((folder, f"{name}.png"), (f"{name}.png",)):
        path = Code.path_resource("..", "MisIconos", *parts)
        if os.path.isfile(path):
            own = QtGui.QPixmap(path)
            if not own.isNull():
                return adapt_pixmap(own)
    return adapt_pixmap(original) if name else original


_original_set_style = None


def install():
    global _original_set_style
    if _original_set_style is not None:
        return
    _original_set_style = QtWidgets.QWidget.setStyleSheet

    def set_style(widget, css):
        _original_set_style(widget, dark_css(css) if is_dark() else css)

    QtWidgets.QWidget.setStyleSheet = set_style
