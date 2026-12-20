# coding:utf-8
"""Review and edit transcripts line by line, then export subtitle files."""

import os
from collections import Counter
from typing import Dict, List

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QAbstractItemView, QFileDialog, QHBoxLayout, QHeaderView, QTableWidgetItem, QWidget
from qfluentwidgets import (BodyLabel, CaptionLabel, CheckBox, ComboBox, PrimaryPushButton, PushButton, SwitchButton,
                            TableWidget)

from cohere_asr.subtitle_readers import SUBTITLE_EXTENSIONS
from cohere_asr.subtitle_writers import RENDERERS, SUBTITLE_FORMATS, WORD_TIMED_RENDERERS, ExportOptions, SubtitleText
from cohere_asr.transcript import SubtitleLine, Transcript
from subtitle_translation.ollama import OllamaClient

from .i18n import tr
from .settings import AppSettings
from .time_text import format_time, parse_time
from .translation_panel import TranslationPanel
from .widgets import FolderPicker, Page, option_row, select_by_data

ENCODING_LABELS = {"utf-8": "results.encoding.utf8", "utf-8-sig": "results.encoding.utf8_bom"}
SUBTITLE_TEXT_LABELS = {
    SubtitleText.ORIGINAL: "results.subtitle_text.original",
    SubtitleText.TRANSLATION: "results.subtitle_text.translation",
    SubtitleText.BOTH: "results.subtitle_text.both",
}
START_COLUMN, END_COLUMN, TEXT_COLUMN, TRANSLATION_COLUMN = range(4)


class ResultsPage(Page):
    export_requested = Signal(list)  # the Transcripts to export
    invalid_time = Signal(str)  # the text that was not a time
    subtitles_chosen = Signal(list)  # paths of subtitle files to open

    def __init__(self, parent=None, translation_client: OllamaClient = OllamaClient()):
        super().__init__("resultsPage", tr("results.title"), parent)
        self.transcripts: Dict[str, Transcript] = {}
        self.models_listed = False
        self._build_editor_card()
        self.translation = TranslationPanel(translation_client)
        self.add_card().addWidget(self.translation)
        self._build_export_card()
        self._show_selected()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self.models_listed:  # asked once when first needed, not at start-up
            self.models_listed = True
            self.translation.refresh_models()

    # --- building ---------------------------------------------------------------------------------

    def _build_editor_card(self) -> None:
        rows = self.add_card()
        self.file_choice = ComboBox()
        self.file_choice.setMinimumWidth(360)
        self.file_choice.currentIndexChanged.connect(self._show_selected)
        self.open_subtitles = PushButton(tr("results.open_subtitles"))
        self.open_subtitles.clicked.connect(self._choose_subtitles)
        file_line = QWidget()
        file_row = QHBoxLayout(file_line)
        file_row.setContentsMargins(0, 0, 0, 0)
        file_row.addWidget(self.file_choice)
        file_row.addWidget(self.open_subtitles)
        rows.addWidget(option_row(tr("results.file"), file_line))

        self.empty_label = BodyLabel(tr("results.empty"))
        rows.addWidget(self.empty_label)
        self.table = TableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([tr("results.col.start"), tr("results.col.end"), tr("results.col.text"),
                                              tr("results.col.translation")])
        for column in (TEXT_COLUMN, TRANSLATION_COLUMN):
            self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked)
        self.table.setMinimumHeight(320)
        self.table.itemChanged.connect(self._on_cell_edited)
        rows.addWidget(self.table)
        rows.addWidget(CaptionLabel(tr("results.edit_hint")))

    def _build_export_card(self) -> None:
        rows = self.add_card()
        formats = QWidget()
        format_line = QHBoxLayout(formats)
        format_line.setContentsMargins(0, 0, 0, 0)
        self.format_boxes = {name: CheckBox(name.upper()) for name in SUBTITLE_FORMATS}
        for box in self.format_boxes.values():
            format_line.addWidget(box)
        rows.addWidget(option_row(tr("results.formats"), formats))

        self.word_timing = SwitchButton()
        self.word_timing.setOnText(tr("common.on"))
        self.word_timing.setOffText(tr("common.off"))
        rows.addWidget(option_row(tr("results.word_timing"), self.word_timing, tr("results.word_timing.hint")))

        self.subtitle_text = ComboBox()
        for choice, label_key in SUBTITLE_TEXT_LABELS.items():
            self.subtitle_text.addItem(tr(label_key), userData=choice.value)
        rows.addWidget(option_row(tr("results.subtitle_text"), self.subtitle_text, tr("results.subtitle_text.hint")))

        self.output_dir = FolderPicker(tr("results.output_dir.placeholder"))
        rows.addWidget(option_row(tr("results.output_dir"), self.output_dir))

        self.encoding = ComboBox()
        for encoding, label_key in ENCODING_LABELS.items():
            self.encoding.addItem(tr(label_key), userData=encoding)
        rows.addWidget(option_row(tr("results.encoding"), self.encoding))

        actions = QHBoxLayout()
        self.export_current = PrimaryPushButton(tr("results.export_current"))
        self.export_all = PushButton(tr("results.export_all"))
        self.export_current.clicked.connect(lambda: self._request_export(self._selected_paths()))
        self.export_all.clicked.connect(lambda: self._request_export(list(self.transcripts)))
        actions.addWidget(self.export_current)
        actions.addWidget(self.export_all)
        actions.addStretch(1)
        rows.addLayout(actions)

    # --- transcripts ------------------------------------------------------------------------------

    def add_transcript(self, transcript: Transcript) -> None:
        path = transcript.source_path
        if path not in self.transcripts:
            self.file_choice.addItem(path, userData=path)
        self.transcripts[path] = transcript
        self._label_file_choices()
        select_by_data(self.file_choice, path)
        self._show_selected()

    def all_transcripts(self) -> List[Transcript]:
        return list(self.transcripts.values())

    def _label_file_choices(self) -> None:
        # The menu finds an entry by its text, so two recordings named alike show their full paths.
        names = [os.path.basename(path) for path in self.transcripts]
        uses = Counter(names)
        for index, (path, name) in enumerate(zip(self.transcripts, names)):
            label = name if uses[name] == 1 else path
            if self.file_choice.itemText(index) != label:
                self.file_choice.setItemText(index, label)

    def selected_formats(self) -> List[str]:
        return [name for name, box in self.format_boxes.items() if box.isChecked()]

    def export_options(self) -> ExportOptions:
        renderers = WORD_TIMED_RENDERERS if self.word_timing.isChecked() else RENDERERS
        return ExportOptions(self.selected_formats(), self.output_dir.folder() or None, self.encoding.currentData(),
                             renderers, SubtitleText(self.subtitle_text.currentData()))

    def selected_transcripts(self) -> List[Transcript]:
        return [self.transcripts[path] for path in self._selected_paths()]

    def show_translated(self, transcript: Transcript) -> None:
        if self.file_choice.currentData() == transcript.source_path:
            self._show_selected()

    def _selected_paths(self) -> List[str]:
        path = self.file_choice.currentData()
        return [path] if path else []

    def _choose_subtitles(self) -> None:
        pattern = " ".join(f"*{extension}" for extension in SUBTITLE_EXTENSIONS)
        paths, _ = QFileDialog.getOpenFileNames(self, tr("results.open_subtitles"), "",
                                                f"{tr('results.subtitle_filter')} ({pattern})")
        if paths:
            self.subtitles_chosen.emit(paths)

    def _request_export(self, paths: List[str]) -> None:
        self.export_requested.emit([self.transcripts[path] for path in paths])

    def _shown_lines(self) -> List[SubtitleLine]:
        return self.transcripts[self.file_choice.currentData()].lines

    def _show_selected(self) -> None:
        has_result = self.file_choice.currentData() in self.transcripts
        self.table.setVisible(has_result)
        self.empty_label.setVisible(not has_result)
        self.export_current.setEnabled(has_result)
        self.export_all.setEnabled(has_result)
        self.translation.allow_starting(has_result)
        if has_result:
            self._fill_table(self._shown_lines())

    def _fill_table(self, lines: List[SubtitleLine]) -> None:
        self.table.blockSignals(True)  # filling is not editing
        self.table.setRowCount(len(lines))
        for row, line in enumerate(lines):
            self.table.setItem(row, START_COLUMN, QTableWidgetItem(format_time(line.start)))
            self.table.setItem(row, END_COLUMN, QTableWidgetItem(format_time(line.end)))
            self.table.setItem(row, TEXT_COLUMN, QTableWidgetItem(line.text))
            self.table.setItem(row, TRANSLATION_COLUMN, QTableWidgetItem(line.translation))
        self.table.setColumnHidden(TRANSLATION_COLUMN, not any(line.translation for line in lines))
        self.table.blockSignals(False)
        self.table.resizeColumnToContents(START_COLUMN)
        self.table.resizeColumnToContents(END_COLUMN)

    def _on_cell_edited(self, item: QTableWidgetItem) -> None:
        """Write each edit straight into the transcript, so switching files or exporting keeps it."""
        line = self._shown_lines()[item.row()]
        if item.column() == TEXT_COLUMN:
            line.text = item.text().strip()
            return
        if item.column() == TRANSLATION_COLUMN:
            line.translation = item.text().strip()
            return
        attribute = "start" if item.column() == START_COLUMN else "end"
        try:
            setattr(line, attribute, _checked_time(line, attribute, item.text()))
        except ValueError:
            self.invalid_time.emit(item.text())
        self.table.blockSignals(True)
        item.setText(format_time(getattr(line, attribute)))  # normalised, or the old value back
        self.table.blockSignals(False)

    # --- settings ---------------------------------------------------------------------------------

    def apply_settings(self, settings: AppSettings) -> None:
        for name, box in self.format_boxes.items():
            box.setChecked(name in settings.export_formats)
        self.output_dir.set_folder(settings.output_dir)
        select_by_data(self.encoding, settings.encoding)
        self.word_timing.setChecked(settings.word_timing)
        select_by_data(self.subtitle_text, settings.subtitle_text)
        self.translation.apply_settings(settings)

    def store_settings(self, settings: AppSettings) -> None:
        settings.export_formats = self.selected_formats()
        settings.output_dir = self.output_dir.folder()
        settings.encoding = self.encoding.currentData()
        settings.word_timing = self.word_timing.isChecked()
        settings.subtitle_text = self.subtitle_text.currentData()
        self.translation.store_settings(settings)


def _checked_time(line: SubtitleLine, attribute: str, text: str) -> float:
    """The edited start or end time; raises ValueError unless it parses and keeps start before end."""
    value = parse_time(text)
    start, end = (value, line.end) if attribute == "start" else (line.start, value)
    if start >= end:
        raise ValueError(text)
    return value
