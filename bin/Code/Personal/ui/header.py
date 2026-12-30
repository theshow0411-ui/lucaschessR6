"""Cabecera de la apertura: nombre en negrita y código ECO, alineada con la barra de botones."""
import html
import re

import Code

_ECO = re.compile(r"^(.*?)\s*\(([A-E]\d\d)\)\s*$", re.S)


def split_opening(text):
    found = _ECO.match(text)
    return (found.group(1), found.group(2)) if found else (text, "")


def apply(information):
    label = information.lb_opening
    text = label.text()
    if text.startswith("<b>"):
        return
    name, eco = split_opening(text)
    body = f"<b>{html.escape(name)}</b>"
    if eco:
        body += f"<br>Código ECO: {eco}"
    label.setText(body)
    base = getattr(information.w_parent, "base", information.w_parent)
    toolbar = getattr(base, "tb", None)
    if toolbar is not None and toolbar.height() > 40:
        label.setMinimumHeight(toolbar.height())  # la línea inferior continúa la de la barra; crece si no cabe
    color = Code.dic_colors.get("FOREGROUND", "#24211e")
    label.setStyleSheet(
        f"QLabel {{ color: {color}; background: transparent; border: none;"
        " border-bottom: 1px solid #8f8a80; padding: 2px 8px; }"
    )
