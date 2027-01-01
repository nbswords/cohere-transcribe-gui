# coding:utf-8
"""Background threads for the slow steps, so the window stays responsive."""

import logging
from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING, List

from PySide6.QtCore import QThread, Signal

from cohere_asr.load_options import LoadOptions
from cohere_asr.progress import Cancelled, Stage
from cohere_asr.request import TranscriptionRequest
from cohere_asr.transcript import Transcript
from subtitle_translation.line_translator import LineTranslator, TranslationStopped
from subtitle_translation.ollama import OllamaClient, OllamaUnavailable

from .progress_estimate import (STAGE_SHARES_WITH_VOICE_DETECTION, STAGE_SHARES_WITHOUT_VOICE_DETECTION,
                                BatchProgress)

# The engine (torch, transformers) takes seconds to import, so only the threads below import it,
# never this module: the window opens first. Both start with the same module, so when the
# two overlap, the second waits for the first instead of importing the same packages in another order.
if TYPE_CHECKING:
    from cohere_asr.transcriber import CohereTranscriber

log = logging.getLogger(__name__)

# macOS gives a new thread only 512 KB, too thin for PyTorch; Windows and Linux give megabytes.
MODEL_THREAD_STACK_BYTES = 16 * 2**20


class EngineLoadWorker(QThread):
    """Imports the engine ahead of the first model load, so pressing Start does not wait for it."""

    ready = Signal(bool)  # whether there is a usable graphics card

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStackSize(MODEL_THREAD_STACK_BYTES)

    def run(self) -> None:
        try:
            import cohere_asr.transcriber  # noqa: F401
            from cohere_asr.gpu import available_backend

            self.ready.emit(available_backend() is not None)
        except Exception:  # loading a model meets the same error and shows it to the user
            log.exception("the engine could not be loaded")


class ModelLoadWorker(QThread):
    loaded = Signal(object)  # CohereTranscriber
    failed = Signal(str)

    def __init__(self, options: LoadOptions, parent=None):
        super().__init__(parent)
        self.setStackSize(MODEL_THREAD_STACK_BYTES)
        self.options = options

    def run(self) -> None:
        try:
            from cohere_asr.transcriber import CohereTranscriber
            from cohere_asr.gpu import release_all_cached_memory

            release_all_cached_memory()  # a load that failed earlier may have left some
            self.loaded.emit(CohereTranscriber(self.options))
        except Exception as error:  # shown to the user; the thread must not die silently
            self.failed.emit(f"{type(error).__name__}: {error}")


class TranscribeWorker(QThread):
    file_started = Signal(int, str)  # index, path
    progress = Signal(float, str, float)  # batch fraction 0..1, Stage value, seconds left (-1: not known yet)
    file_done = Signal(object)  # Transcript
    file_failed = Signal(str, str)  # path, error
    memory_ran_short = Signal(int)  # pieces per batch from now on
    batch_done = Signal()
    batch_cancelled = Signal()

    def __init__(self, transcriber: "CohereTranscriber", paths: List[str], request: TranscriptionRequest, parent=None):
        super().__init__(parent)
        self.setStackSize(MODEL_THREAD_STACK_BYTES)
        self.transcriber = transcriber
        self.paths = paths
        self.request = request
        self.cancel_was_requested = False

    def cancel(self) -> None:
        self.cancel_was_requested = True

    def run(self) -> None:
        try:
            self.transcriber.transcribe_files(self.paths, self.request, _SignalEvents(self))
        except Cancelled:
            pass
        except Exception as error:  # the batch must still end, or the window stays in its running state
            log.exception("transcription batch failed")
            self.file_failed.emit("", f"{type(error).__name__}: {error}")
        self.transcriber = None  # a finished worker must not keep the model in GPU memory
        (self.batch_cancelled if self.cancel_was_requested else self.batch_done).emit()


class _SignalEvents:
    """Turns the engine's news into the worker's signals, with the batch's progress and time left."""

    def __init__(self, worker: TranscribeWorker):
        self.worker = worker
        shares = (STAGE_SHARES_WITH_VOICE_DETECTION if worker.request.voice_detection
                  else STAGE_SHARES_WITHOUT_VOICE_DETECTION)
        self.progress = BatchProgress(len(worker.paths), shares)

    def file_started(self, index: int, path: str) -> None:
        self.worker.file_started.emit(index, path)

    def stage_progress(self, index: int, stage: Stage, fraction: float) -> None:
        self._emit_progress(self.progress.update(index, stage, fraction), stage)

    def file_done(self, index: int, transcript: Transcript) -> None:
        self._emit_progress(self.progress.finish_file(index), Stage.TRANSCRIBING)
        self.worker.file_done.emit(transcript)

    def file_failed(self, index: int, path: str, error: Exception) -> None:
        self._emit_progress(self.progress.finish_file(index), Stage.TRANSCRIBING)
        self.worker.file_failed.emit(path, f"{type(error).__name__}: {error}")

    def memory_ran_short(self, pieces_per_batch: int) -> None:
        self.worker.memory_ran_short.emit(pieces_per_batch)

    def cancel_requested(self) -> bool:
        return self.worker.cancel_was_requested

    def _emit_progress(self, fraction: float, stage: Stage) -> None:
        seconds_left = self.progress.seconds_left()
        self.worker.progress.emit(fraction, stage.value, -1.0 if seconds_left is None else seconds_left)


# Ollama answers in milliseconds; one that hangs must not keep the closing window open.
SECONDS_TO_FREE_THE_MODEL_ON_CLOSING = 2


@dataclass(frozen=True)
class MissedLine:
    """A subtitle line the model could not translate."""

    path: str
    start: float


class TranslateWorker(QThread):
    progress = Signal(str, int, int)  # file path, lines done, lines in the file
    file_done = Signal(object)  # Transcript, with its translations filled in
    file_interrupted = Signal(object, int)  # Transcript, and how many of its lines were translated before the end
    failed = Signal(str)
    all_done = Signal(int, object)  # files translated, and the MissedLines among them
    stopped = Signal()

    def __init__(self, client: OllamaClient, model: str, target_language: str, transcripts: List[Transcript],
                 parent=None):
        super().__init__(parent)
        self.client = client
        self.model = model
        self.target_language = target_language
        self.transcripts = transcripts
        self.stop_was_requested = False
        self.missed_lines: List[MissedLine] = []

    def stop(self) -> None:
        self.stop_was_requested = True

    def abandon(self) -> None:
        """Free the model's memory from the caller's thread, for when the process ends before this one can."""
        self.stop()
        self._release_model(timeout=SECONDS_TO_FREE_THE_MODEL_ON_CLOSING)

    def run(self) -> None:
        try:
            for transcript in self.transcripts:
                self._translate(transcript)
                self.file_done.emit(transcript)
            self.all_done.emit(len(self.transcripts), self.missed_lines)
        except TranslationStopped:
            self.stopped.emit()
        except Exception as error:  # shown to the user; the thread must not die silently
            log.exception("translation failed")
            self.failed.emit(f"{type(error).__name__}: {error}")
        finally:
            self._release_model()

    def _translate(self, transcript: Transcript) -> None:
        # A line cleared in the table is deleted on export, so it is not sent to the model.
        lines = [line for line in transcript.lines if line.text.strip()]
        translator = LineTranslator(partial(self.client.chat, self.model), transcript.language, self.target_language)
        done = 0

        def keep(translations: List[str]) -> None:
            nonlocal done
            for line, translation in zip(lines[done:], translations):
                line.translation = translation
            done += len(translations)
            self.progress.emit(transcript.source_path, done, len(lines))

        try:
            translator.translate([line.text for line in lines], on_batch=keep,
                                 should_stop=lambda: self.stop_was_requested)
        except Exception:
            if done:
                self.file_interrupted.emit(transcript, done)
            raise
        missed = [MissedLine(transcript.source_path, line.start) for line in lines if not line.translation]
        for line in missed:
            log.warning("no translation for the line at %.1f s of %s", line.start, line.path)
        self.missed_lines += missed

    def _release_model(self, **options: float) -> None:
        try:
            self.client.release(self.model, **options)
        except OllamaUnavailable:  # nothing held, or Ollama already gone: no memory to give back
            pass
