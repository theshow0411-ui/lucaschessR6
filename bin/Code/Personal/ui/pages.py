"""Ventanas grandes como "páginas" sobre la principal, y barra de título oscura en Windows."""
import ctypes
import os

from PySide6 import QtCore, QtGui, QtWidgets

import Code

MIN_WIDTH = 600
MIN_HEIGHT = 400
MIN_AREA = 0.22  # parte de la ventana principal a partir de la cual se reemplaza


def _main_window():
    procesador = getattr(Code, "procesador", None)
    return getattr(procesador, "main_window", None)


def on_screen(window):
    """El programa a veces aparta la ventana principal fuera de la pantalla o la minimiza."""
    if not window.isVisible() or window.isMinimized():
        return False
    return any(screen.geometry().intersects(window.geometry()) for screen in QtGui.QGuiApplication.screens())


def is_page(dialog, main):
    if main is None or dialog is main:
        return False
    if dialog.windowFlags() & QtCore.Qt.WindowType.FramelessWindowHint:
        return False  # avisos de carga y similares siguen flotando
    size = dialog.size() if dialog.testAttribute(QtCore.Qt.WidgetAttribute.WA_Resized) else dialog.sizeHint()
    width, height = size.width(), size.height()
    return width >= MIN_WIDTH and height >= MIN_HEIGHT and width * height >= MIN_AREA * main.width() * main.height()


class _Follow(QtCore.QObject):
    """Si la ventana principal se mueve o cambia de tamaño, la página la sigue."""

    def __init__(self, dialog, main):
        super().__init__(dialog)
        self.dialog = dialog
        self.main = main
        main.installEventFilter(self)

    def eventFilter(self, obj, event):
        moved = event.type() in (QtCore.QEvent.Type.Move, QtCore.QEvent.Type.Resize)
        if moved and on_screen(self.main):
            self.dialog.setGeometry(self.main.geometry())
        return False


def before_show(dialog):
    """La llama LCDialog justo antes de mostrarse."""
    main = _main_window()
    if getattr(dialog, "_personal_page", False):
        if on_screen(main):
            dialog.setGeometry(main.geometry())
        return
    if not is_page(dialog, main):
        return
    if not on_screen(main):
        # No hay página debajo: ventana normal maximizada, nunca fuera de la pantalla
        dialog.setWindowState(dialog.windowState() | QtCore.Qt.WindowState.WindowMaximized)
        return
    dialog._personal_page = True
    dialog.setWindowFlags(QtCore.Qt.WindowType.Dialog | QtCore.Qt.WindowType.FramelessWindowHint)
    dialog.setGeometry(main.geometry())
    _Follow(dialog, main)


def dark_title_bar(window):
    if os.name != "nt":
        return
    value = ctypes.c_int(1)
    handle = ctypes.c_void_p(int(window.winId()))
    for attribute in (20, 19):  # 19 en versiones antiguas de Windows 10
        if ctypes.windll.dwmapi.DwmSetWindowAttribute(handle, attribute, ctypes.byref(value), ctypes.sizeof(value)) == 0:
            break


class _TitleBars(QtCore.QObject):
    def eventFilter(self, obj, event):
        if event.type() == QtCore.QEvent.Type.Show and isinstance(obj, QtWidgets.QWidget) and obj.isWindow():
            if Code.configuration.x_style_mode in ("Dark", "Moderno oscuro"):
                dark_title_bar(obj)
        return False


_title_bars = None


def install(app):
    global _title_bars
    from Code.Personal.ui import theme

    theme.install()
    if _title_bars is None:
        _title_bars = _TitleBars(app)
        app.installEventFilter(_title_bars)
        from Code.Personal.ui import symbols

        symbols.ResultWatcher(app)
