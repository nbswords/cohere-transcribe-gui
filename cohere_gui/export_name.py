# coding:utf-8
"""Ask the user where to save one file's subtitles, and under what name."""

import os
from typing import List, Optional

from PySide6.QtWidgets import QFileDialog, QWidget

from cohere_asr.subtitle_writers import SUBTITLE_FORMATS

from .i18n import tr


def ask_base_path(parent: QWidget, suggested: str, formats: List[str]) -> Optional[str]:
    """The chosen path without extension, as one name serves every format; None when the user cancels."""
    pattern = " ".join(f"*.{name}" for name in formats)
    title = tr("results.name_title", formats=", ".join(name.upper() for name in formats))
    # The system's own overwrite question knows only the one path typed, so the window asks for every format instead.
    path, _ = QFileDialog.getSaveFileName(parent, title, f"{suggested}.{formats[0]}",
                                          f"{tr('results.subtitle_filter')} ({pattern})",
                                          options=QFileDialog.Option.DontConfirmOverwrite)
    return _without_subtitle_extension(os.path.normpath(path)) if path else None


def _without_subtitle_extension(path: str) -> str:
    base, extension = os.path.splitext(path)
    return base if extension[1:].lower() in SUBTITLE_FORMATS else path  # "talk.chinese" is a name, not an extension
