# coding:utf-8
"""The Results page's translation controls: target language, Ollama model, and progress."""

from typing import List

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget
from qfluentwidgets import CaptionLabel, ComboBox, PrimaryPushButton, ProgressBar, PushButton

from subtitle_translation.languages import TARGET_LANGUAGES
from subtitle_translation.ollama import OllamaClient, OllamaUnavailable
from subtitle_translation.recommendation import RECOMMENDED_MODEL, is_recommended

from .i18n import tr
from .settings import AppSettings
from .widgets import option_row, select_by_data


class TranslationPanel(QWidget):
    translate_current = Signal()
    translate_all = Signal()
    stop = Signal()

    def __init__(self, client: OllamaClient, parent=None):
        super().__init__(parent)
        self.client = client
        self.saved_model = ""
        self._has_transcripts = False
        self._running = False
        rows = QVBoxLayout(self)
        rows.setContentsMargins(0, 0, 0, 0)
        rows.setSpacing(10)
        self._build_choices(rows)
        self._build_actions(rows)
        self.show_idle()

    def _build_choices(self, rows: QVBoxLayout) -> None:
        self.target = ComboBox()
        for code, language in TARGET_LANGUAGES.items():
            self.target.addItem(language.native_name, userData=code)
        rows.addWidget(option_row(tr("translate.target"), self.target))

        model_controls = QWidget()
        model_line = QHBoxLayout(model_controls)
        model_line.setContentsMargins(0, 0, 0, 0)
        self.model = ComboBox()
        self.model.setMinimumWidth(260)
        refresh = PushButton(tr("translate.refresh"))
        refresh.clicked.connect(self.refresh_models)
        model_line.addWidget(self.model)
        model_line.addWidget(refresh)
        rows.addWidget(option_row(tr("translate.model"), model_controls, tr("translate.model.hint")))

        self.status = CaptionLabel()
        self.status.setWordWrap(True)
        self.status.hide()
        rows.addWidget(self.status)

    def _build_actions(self, rows: QVBoxLayout) -> None:
        actions = QHBoxLayout()
        self.current_button = PrimaryPushButton(tr("translate.current"))
        self.all_button = PushButton(tr("translate.all"))
        self.stop_button = PushButton(tr("translate.stop"))
        self.current_button.clicked.connect(self.translate_current)
        self.all_button.clicked.connect(self.translate_all)
        self.stop_button.clicked.connect(self.stop)
        for button in (self.current_button, self.all_button, self.stop_button):
            actions.addWidget(button)
        actions.addStretch(1)
        rows.addLayout(actions)

        self.progress_text = CaptionLabel()
        self.progress = ProgressBar()
        rows.addWidget(self.progress_text)
        rows.addWidget(self.progress)

    # --- models -----------------------------------------------------------------------------------

    def refresh_models(self) -> None:
        """List the models Ollama has installed, the recommended one first."""
        chosen = self.chosen_model() or self.saved_model
        self.model.clear()
        try:
            installed = self.client.installed_models()
        except OllamaUnavailable:
            self._show_status(tr("translate.no_ollama"))
            return
        for name in _recommended_first(installed):
            label = tr("translate.recommended", name=name) if is_recommended(name) else name
            self.model.addItem(label, userData=name)
        select_by_data(self.model, chosen)
        has_recommended = any(is_recommended(name) for name in installed)
        self._show_status("" if has_recommended else tr("translate.recommended_missing", model=RECOMMENDED_MODEL))

    def _show_status(self, text: str) -> None:
        self.status.setText(text)
        self.status.setVisible(bool(text))

    def chosen_model(self) -> str:
        return self.model.currentData() or ""

    def chosen_target(self) -> str:
        return self.target.currentData()

    # --- running ----------------------------------------------------------------------------------

    def allow_starting(self, has_transcripts: bool) -> None:
        """Translating needs a transcript, so the start buttons wait for one, as the export buttons do."""
        self._has_transcripts = has_transcripts
        if not self._running:
            self._enable_starts()

    def show_running(self) -> None:
        self._running = True
        for widget in self._choices() + self._starts():
            widget.setEnabled(False)
        for widget in self._run_controls():
            widget.show()
        self.progress_text.setText("")
        self.progress.setValue(0)

    def show_idle(self) -> None:
        self._running = False
        for widget in self._choices():
            widget.setEnabled(True)
        self._enable_starts()
        for widget in self._run_controls():
            widget.hide()

    def show_progress(self, name: str, done: int, total: int) -> None:
        self.progress_text.setText(tr("translate.progress", name=name, done=done, total=total))
        self.progress.setValue(round(100 * done / total) if total else 100)

    def _enable_starts(self) -> None:
        for widget in self._starts():
            widget.setEnabled(self._has_transcripts)

    def _choices(self) -> List[QWidget]:
        return [self.target, self.model]

    def _starts(self) -> List[QWidget]:
        return [self.current_button, self.all_button]

    def _run_controls(self) -> List[QWidget]:
        return [self.stop_button, self.progress_text, self.progress]

    # --- settings ---------------------------------------------------------------------------------

    def apply_settings(self, settings: AppSettings) -> None:
        select_by_data(self.target, settings.translation_target)
        self.saved_model = settings.translation_model
        select_by_data(self.model, settings.translation_model)

    def store_settings(self, settings: AppSettings) -> None:
        settings.translation_target = self.chosen_target()
        settings.translation_model = self.chosen_model() or self.saved_model


def _recommended_first(names: List[str]) -> List[str]:
    return sorted(names, key=lambda name: (not is_recommended(name), name))
