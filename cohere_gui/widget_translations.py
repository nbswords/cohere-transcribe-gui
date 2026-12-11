# coding:utf-8
"""Translate the text that Qt and QFluentWidgets draw themselves (tooltips, dialog buttons)."""

from typing import List

from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator
from PySide6.QtWidgets import QApplication
from qfluentwidgets import FluentTranslator


def install_widget_translators(app: QApplication, language: str) -> List[QTranslator]:
    """Install translators for `language` (an i18n code such as "zh_TW"); keep the returned list alive."""
    locale = QLocale(language)
    qt_translator = QTranslator(app)
    qt_translator.load(locale, "qtbase", "_", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath))
    translators = [FluentTranslator(locale, app), qt_translator]
    for translator in translators:
        if not translator.isEmpty():
            app.installTranslator(translator)
    return translators
