# coding:utf-8
"""The app's icon: one SVG drawing, used for the window and turned into the .exe's .ico at build time."""

import os
import struct

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QIcon, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

APP_ICON_SVG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "app_icon.svg")
# The sizes Windows picks from for the taskbar, title bar, Explorer views and the desktop.
WINDOWS_ICON_SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)


def app_icon() -> QIcon:
    return QIcon(APP_ICON_SVG)


def write_windows_icon(path: str) -> None:
    pngs = [_render_png(size) for size in WINDOWS_ICON_SIZES]
    with open(path, "wb") as file:
        file.write(_ico_bytes(list(zip(WINDOWS_ICON_SIZES, pngs))))


def _render_png(size: int) -> bytes:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    QSvgRenderer(APP_ICON_SVG).render(painter)
    painter.end()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(data)


def _ico_bytes(images: list[tuple[int, bytes]]) -> bytes:
    # An .ico file is a header, one directory entry per size, then the images; since Windows Vista each
    # image may be a whole PNG file. A size of 256 is stored as 0 because the field is one byte.
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = len(header) + 16 * len(images)
    entries, payload = b"", b""
    for size, png in images:
        stored_size = size % 256
        entries += struct.pack("<BBBBHHII", stored_size, stored_size, 0, 0, 1, 32, len(png), offset + len(payload))
        payload += png
    return header + entries + payload
