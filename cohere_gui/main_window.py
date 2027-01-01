# coding:utf-8
"""The main window: wires the pages to the model and the background workers."""

import logging
import os
import time
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, List, Optional

from PySide6.QtCore import Qt
from qfluentwidgets import FluentIcon, FluentWindow, InfoBar, InfoBarPosition, MessageBox, NavigationItemPosition

from cohere_asr.subtitle_readers import is_subtitle_file, read_all
from cohere_asr.subtitle_writers import ExportOptions, existing_targets, output_base_paths, write_subtitles
from cohere_asr.load_options import LoadOptions
from cohere_asr.request import TranscriptionRequest
from cohere_asr.transcript import Transcript
from subtitle_translation.recommendation import MEMORY_FOR_TRANSLATION_GIB

from .app_icon import app_icon
from .export_name import ask_base_path
from .i18n import tr
from .model_page import ModelPage
from .model_session import ModelSession
from .process_exit import exit_without_cleanup
from .results_page import ResultsPage
from .settings import AppSettings, save_settings
from .settings_page import SettingsPage
from .time_text import format_duration, format_time
from .transcribe_page import TranscribePage
from .workers import MissedLine, TranscribeWorker, TranslateWorker

if TYPE_CHECKING:
    from cohere_asr.transcriber import CohereTranscriber


@dataclass(frozen=True)
class PendingBatch:
    paths: List[str]
    request: TranscriptionRequest


log = logging.getLogger(__name__)

MISSED_LINES_LISTED = 8


def _where(missed_lines: List[MissedLine]) -> str:
    listed = [f"{os.path.basename(line.path)} {format_time(line.start)}" for line in missed_lines[:MISSED_LINES_LISTED]]
    return "\n".join(listed + (["…"] if len(missed_lines) > MISSED_LINES_LISTED else []))


class MainWindow(FluentWindow):
    def __init__(self, settings: AppSettings, settings_file: str):
        super().__init__()
        self.settings = settings
        self.settings_file = settings_file
        self.model = ModelSession(self)
        self.transcribe_worker: Optional[TranscribeWorker] = None
        self.translate_worker: Optional[TranslateWorker] = None
        self.pending_batch: Optional[PendingBatch] = None  # Start was pressed before the model was loaded
        self.finished_count = 0
        self.failed_count = 0

        self.model_page = ModelPage(self)
        self.transcribe_page = TranscribePage(self)
        self.results_page = ResultsPage(self)
        self.settings_page = SettingsPage(settings_file, self)
        self.pages = (self.model_page, self.transcribe_page, self.results_page, self.settings_page)
        self._add_navigation()
        self._connect_signals()
        for page in self.pages:
            page.apply_settings(settings)

        self.setWindowTitle(tr("app.title"))
        # The Fluent title bar shows only an icon set on the window, not the application's.
        self.setWindowIcon(app_icon())
        self.resize(1100, 820)
        self.setAcceptDrops(True)

    def _add_navigation(self) -> None:
        self.addSubInterface(self.transcribe_page, FluentIcon.MICROPHONE, tr("nav.transcribe"))
        self.addSubInterface(self.results_page, FluentIcon.EDIT, tr("nav.results"))
        self.addSubInterface(self.model_page, FluentIcon.ROBOT, tr("nav.model"))
        self.addSubInterface(self.settings_page, FluentIcon.SETTING, tr("nav.settings"),
                             position=NavigationItemPosition.BOTTOM)

    def _connect_signals(self) -> None:
        self.model.engine_ready.connect(self.model_page.show_gpu_found)
        self.model.loaded.connect(self._on_model_loaded)
        self.model.failed.connect(self._on_model_failed)
        self.model_page.load_requested.connect(self.load_model)
        self.model_page.unload_requested.connect(self.unload_model)
        self.transcribe_page.start_requested.connect(self.start_transcription)
        self.transcribe_page.cancel_requested.connect(self.cancel_transcription)
        self.results_page.export_requested.connect(self.export)
        self.results_page.subtitles_chosen.connect(self.open_subtitles)
        translation = self.results_page.translation
        translation.translate_current.connect(lambda: self.translate(self.results_page.selected_transcripts()))
        translation.translate_all.connect(lambda: self.translate(self.results_page.all_transcripts()))
        translation.stop.connect(self.stop_translation)
        self.results_page.invalid_time.connect(lambda text: self._notify_error(tr("results.bad_time", value=text)))

    # --- model ------------------------------------------------------------------------------------

    def load_model(self) -> bool:
        """Start loading the chosen model, unless a load is already running; False if the choice is invalid."""
        if self.model.is_loading():
            return True
        problem = self.model_page.selection_problem()
        if problem:
            self._notify_error(problem)
            return False
        self.model_page.lock_controls()
        self.model_page.show_status(tr("model.status.loading"))
        self.model.load(self._chosen_load_options())
        return True

    def _chosen_load_options(self) -> LoadOptions:
        return self.model_page.load_options(cache_dir=self.settings_page.cache_folder())

    def unload_model(self) -> None:
        if self.transcribe_worker is None and not self.model.is_loading():
            self.model.release()
            self.model_page.show_status(tr("model.status.none"))

    def _on_model_loaded(self, transcriber: "CohereTranscriber") -> None:
        self.model_page.unlock_controls()
        self.model_page.show_status(tr("model.status.loaded", model=os.path.basename(self.model_page.selected_model()),
                                       device=transcriber.device.type.upper(),
                                       precision=str(transcriber.dtype).replace("torch.", "")))
        self._notify_success(tr("model.loaded"))
        if transcriber.is_short_of_graphics_memory():
            self._notify_warning(tr("model.memory_short", free=f"{transcriber.free_graphics_memory_gib():.1f}"))
        if self.pending_batch is not None:
            batch, self.pending_batch = self.pending_batch, None
            self._run_worker(batch)

    def _on_model_failed(self, error: str) -> None:
        log.error("model load failed: %s", error)
        self.model_page.unlock_controls()
        self.model_page.show_status(tr("model.status.none"))
        if self.pending_batch is not None:
            self.pending_batch = None
            self.transcribe_page.stop_running()
            self.transcribe_page.show_current_file("")
        self._notify_error(error, title=tr("model.load_failed"))

    # --- transcription ----------------------------------------------------------------------------

    def start_transcription(self) -> None:
        paths = self.transcribe_page.paths()
        if not paths:
            self._notify_error(tr("transcribe.no_files"))
            return
        if self.translate_worker is not None:  # both models on one graphics card would fight for its memory
            self._notify_error(tr("translate.running"))
            return
        # The files and options are fixed now, so edits made while the model loads do not change this batch.
        batch = PendingBatch(paths, self.transcribe_page.request())
        if self.model.has_loaded(self._chosen_load_options()):
            self.transcribe_page.start_running()
            self._run_worker(batch)
            return
        # Loading first (or reloading after the model, device or precision changed) is what the
        # user expects from Start; the batch then begins by itself.
        if self.load_model():
            self.pending_batch = batch
            self.transcribe_page.start_running()
            self.transcribe_page.show_current_file(tr("model.status.loading"))

    def cancel_transcription(self) -> None:
        if self.transcribe_worker is not None:
            self.transcribe_worker.cancel()
        elif self.pending_batch is not None:
            # The model keeps loading, but no batch starts when it is ready.
            self.pending_batch = None
            self.transcribe_page.stop_running()
            self._show_batch_cancelled()

    def _run_worker(self, batch: PendingBatch) -> None:
        paths = batch.paths
        self.finished_count = self.failed_count = 0
        self.batch_started = time.monotonic()
        self.model_page.lock_controls()
        worker = TranscribeWorker(self.model.transcriber, paths, batch.request, self)
        worker.file_started.connect(lambda index, path: self.transcribe_page.show_current_file(
            tr("transcribe.file_progress", index=index + 1, total=len(paths), name=os.path.basename(path))))
        worker.progress.connect(self.transcribe_page.show_progress)
        worker.file_done.connect(self._on_file_done)
        worker.file_failed.connect(self._on_file_failed)
        worker.memory_ran_short.connect(lambda count: self.transcribe_page.add_log_line(
            tr("transcribe.memory_ran_short", count=count)))
        worker.batch_done.connect(self._on_batch_done)
        worker.batch_cancelled.connect(self._on_batch_cancelled)
        worker.finished.connect(worker.deleteLater)
        self.transcribe_worker = worker
        worker.start()

    def _on_file_done(self, transcript: Transcript) -> None:
        self.finished_count += 1
        self.results_page.add_transcript(transcript)
        self.transcribe_page.add_log_line(tr("transcribe.file_done", name=os.path.basename(transcript.source_path),
                                             length=format_duration(transcript.duration), lines=len(transcript.lines)))

    def _on_file_failed(self, path: str, error: str) -> None:
        log.error("transcription failed for %s: %s", path, error)
        self.failed_count += 1
        self.transcribe_page.add_log_line(tr("transcribe.file_failed", name=os.path.basename(path), error=error))

    def _on_batch_done(self) -> None:
        self._end_batch()
        self.transcribe_page.show_current_file("")
        self.transcribe_page.show_finished()
        # Files share GPU batches, so their times overlap; only the batch's total time means something.
        summary = tr("transcribe.finished_detail", done=self.finished_count, failed=self.failed_count,
                     time=format_duration(time.monotonic() - self.batch_started))
        self.transcribe_page.add_log_line(summary)
        self._notify_success(summary, title=tr("transcribe.finished"))
        if self.finished_count:
            self.switchTo(self.results_page)

    def _on_batch_cancelled(self) -> None:
        self._end_batch()
        self._show_batch_cancelled()

    def _end_batch(self) -> None:
        self.transcribe_worker = None
        self.model_page.unlock_controls()
        self.transcribe_page.stop_running()

    def _show_batch_cancelled(self) -> None:
        self.transcribe_page.show_current_file(tr("transcribe.cancelled"))

    # --- translation ------------------------------------------------------------------------------

    def translate(self, transcripts: List[Transcript]) -> None:
        panel = self.results_page.translation
        if not transcripts or self.translate_worker is not None:
            return
        if self.transcribe_worker is not None or self.model.is_loading():
            self._notify_error(tr("translate.busy"))
            return
        if not panel.chosen_model():
            self._notify_error(tr("translate.no_model"))
            return
        self._make_room_for_translation()
        worker = TranslateWorker(panel.client, panel.chosen_model(), panel.chosen_target(), transcripts, self)
        worker.progress.connect(lambda path, done, total: panel.show_progress(os.path.basename(path), done, total))
        worker.file_done.connect(self.results_page.show_translated)
        worker.file_interrupted.connect(self._on_translation_interrupted)
        worker.all_done.connect(self._on_translation_done)
        worker.stopped.connect(lambda: self._notify_success("", title=tr("translate.stopped")))
        worker.failed.connect(lambda error: self._notify_error(error, title=tr("translate.failed")))
        worker.finished.connect(self._end_translation)
        worker.finished.connect(worker.deleteLater)
        self.translate_worker = worker
        panel.show_running()
        worker.start()

    def _on_translation_interrupted(self, transcript: Transcript, lines_kept: int) -> None:
        self.results_page.show_translated(transcript)
        self._notify_warning(tr("translate.kept_lines", name=os.path.basename(transcript.source_path), count=lines_kept))

    def _on_translation_done(self, file_count: int, missed_lines: List[MissedLine]) -> None:
        self._notify_success(tr("translate.finished_detail", count=file_count), title=tr("translate.finished"))
        if missed_lines:
            # Stays until closed: the times are for finding the lines in the table.
            self._notify_warning(tr("translate.missed_lines", count=len(missed_lines), lines=_where(missed_lines)),
                                 duration=-1)

    def stop_translation(self) -> None:
        if self.translate_worker is not None:
            self.translate_worker.stop()

    def _make_room_for_translation(self) -> None:
        """Unload the transcription model when the graphics card cannot also hold the translation model."""
        transcriber = self.model.transcriber
        free = transcriber.free_graphics_memory_gib() if transcriber else None
        if free is not None and free < MEMORY_FOR_TRANSLATION_GIB:
            self.unload_model()
            self._notify_warning(tr("translate.freed_memory"))

    def _end_translation(self) -> None:
        self.translate_worker = None
        self.results_page.translation.show_idle()

    # --- subtitle files ---------------------------------------------------------------------------

    def open_subtitles(self, paths: List[str]) -> None:
        """Existing subtitles join the results, to be edited, translated and exported like a transcription."""
        transcripts, failures = read_all([os.path.normpath(path) for path in paths])
        for transcript in transcripts:
            self.results_page.add_transcript(transcript)
        if failures:
            self._notify_error(tr("results.open_failed", names="\n".join(os.path.basename(path) for path in failures)))
        if transcripts:
            self.switchTo(self.results_page)

    # --- export -----------------------------------------------------------------------------------

    def export(self, transcripts: List[Transcript]) -> None:
        options = self.results_page.export_options()
        if not options.formats:
            self._notify_error(tr("results.no_format"))
            return
        # Output names are given out over every result, so exporting one file alone picks the same
        # name ("talk (2)") as exporting all of them, and never another recording's file.
        everything = self.results_page.all_transcripts()
        if len(transcripts) == 1:
            options = self._named_by_user(transcripts[0], options, everything)
            if options is None:
                return
        elif not self._may_replace(existing_targets(transcripts, options, everything)):
            return
        try:
            written = write_subtitles(transcripts, options, everything)
        except OSError as error:
            log.error("export failed: %s", error)
            self._notify_error(str(error), title=tr("results.export_failed"))
            return
        self._notify_success("\n".join(written), title=tr("results.exported", count=len(written)))

    def _named_by_user(self, transcript: Transcript, options: ExportOptions,
                       everything: List[Transcript]) -> Optional[ExportOptions]:
        """The options with the name the user chose for this file; None when they cancel."""
        base_path = output_base_paths(options, everything)[transcript.source_path]
        while True:
            base_path = ask_base_path(self, base_path, options.formats)
            if base_path is None:
                return None
            named = replace(options, chosen_base_paths={transcript.source_path: base_path})
            if self._may_replace(existing_targets([transcript], named)):
                return named

    def _may_replace(self, existing: List[str]) -> bool:
        """Ask before an export replaces files, which may hold the user's own corrections."""
        if not existing:
            return True
        names = "\n".join(os.path.basename(path) for path in existing[:10])
        more = "\n…" if len(existing) > 10 else ""
        question = MessageBox(tr("results.replace_title", count=len(existing)), names + more, self)
        return bool(question.exec())

    # --- window -----------------------------------------------------------------------------------

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        paths = [url.toLocalFile() for url in event.mimeData().urls()]
        subtitles = [path for path in paths if is_subtitle_file(path)]
        media = [path for path in paths if not is_subtitle_file(path)]
        if media:
            self.transcribe_page.add_paths(media)
            self.switchTo(self.transcribe_page)
        if subtitles:
            self.open_subtitles(subtitles)

    def closeEvent(self, event) -> None:
        if self._user_work_is_running() and not self._agrees_to_lose_running_work():
            event.ignore()
            return
        for page in self.pages:
            page.store_settings(self.settings)
        save_settings(self.settings, self.settings_file)
        if self.transcribe_worker is not None or self.translate_worker is not None or self.model.is_busy():
            # An import or a model download cannot be interrupted, and a batch on the CPU can take minutes to
            # reach a point where it stops (a translation batch, minutes), so waiting would leave a frozen window. Nothing is lost
            # by ending now: settings are saved, and an interrupted download resumes next time.
            if self.translate_worker is not None:
                # Ollama is another program: it would hold the model in graphics memory for minutes more.
                self.translate_worker.abandon()
            self.end_process_now()
        super().closeEvent(event)

    def _user_work_is_running(self) -> bool:
        return any(work is not None for work in (self.transcribe_worker, self.translate_worker, self.pending_batch))

    def _agrees_to_lose_running_work(self) -> bool:
        # The question is drawn inside the window, so a window closed from the taskbar must be visible to ask it.
        self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        question = MessageBox(tr("closing.title"), tr("closing.what_is_lost"), self)
        # The highlighted button, which Enter presses, keeps the work. Escape rejects the question as the other
        # button does, so only a click on that button counts as agreeing.
        question.yesButton.setText(tr("closing.keep_running"))
        question.cancelButton.setText(tr("closing.close"))
        agreed = []
        question.cancelButton.clicked.connect(lambda: agreed.append(True))
        question.exec()
        return bool(agreed)

    @staticmethod
    def end_process_now() -> None:
        logging.shutdown()
        exit_without_cleanup()

    def _notify_success(self, content: str, title: str = "") -> None:
        InfoBar.success(title, content, duration=4000, position=InfoBarPosition.TOP_RIGHT, parent=self)

    def _notify_warning(self, content: str, duration: int = 10000) -> None:
        InfoBar.warning("", content, duration=duration, position=InfoBarPosition.TOP_RIGHT, parent=self,
                        orient=Qt.Orientation.Vertical)

    def _notify_error(self, content: str, title: str = "") -> None:
        InfoBar.error(title or tr("common.error"), content, duration=-1, position=InfoBarPosition.TOP_RIGHT,
                      parent=self, orient=Qt.Orientation.Vertical)
