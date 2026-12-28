# coding:utf-8
"""Loads the engine and the model in the background, and holds the loaded model."""

import gc
from typing import TYPE_CHECKING, Optional

from PySide6.QtCore import QObject, Signal

from cohere_asr.load_options import LoadOptions

from .workers import EngineLoadWorker, ModelLoadWorker

if TYPE_CHECKING:
    from cohere_asr.transcriber import CohereTranscriber


class ModelSession(QObject):
    engine_ready = Signal(bool)  # whether there is a usable graphics card
    loaded = Signal(object)  # CohereTranscriber
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.transcriber: Optional["CohereTranscriber"] = None
        self.loaded_options: Optional[LoadOptions] = None  # what `transcriber` was loaded with
        self._engine_worker: Optional[EngineLoadWorker] = None
        self._load_worker: Optional[ModelLoadWorker] = None

    def load_engine(self) -> None:
        """Start importing the engine, which every model load needs; call it once the window is open."""
        worker = EngineLoadWorker(self)
        worker.ready.connect(self.engine_ready)
        worker.finished.connect(self._on_engine_worker_finished)
        worker.finished.connect(worker.deleteLater)
        self._engine_worker = worker
        worker.start()

    def is_busy(self) -> bool:
        """Whether a background thread is loading the engine or a model."""
        return self._engine_worker is not None or self.is_loading()

    def is_loading(self) -> bool:
        return self._load_worker is not None

    def has_loaded(self, options: LoadOptions) -> bool:
        return self.transcriber is not None and self.loaded_options == options

    def load(self, options: LoadOptions) -> None:
        """Start loading in the background; ignored while another load is running."""
        if self.is_loading():
            return
        self.release()
        worker = ModelLoadWorker(options, self)
        worker.loaded.connect(lambda transcriber: self._on_loaded(transcriber, options))
        worker.failed.connect(self._on_failed)
        worker.finished.connect(worker.deleteLater)
        self._load_worker = worker
        worker.start()

    def release(self) -> None:
        had_model = self.transcriber is not None
        self.transcriber = None
        self.loaded_options = None
        gc.collect()
        if had_model:  # without one, importing the engine here would freeze the window for seconds
            from cohere_asr.gpu import release_all_cached_memory

            release_all_cached_memory()

    def _on_engine_worker_finished(self) -> None:
        self._engine_worker = None

    def _on_loaded(self, transcriber: "CohereTranscriber", options: LoadOptions) -> None:
        self._load_worker = None
        self.transcriber = transcriber
        self.loaded_options = options
        self.loaded.emit(transcriber)

    def _on_failed(self, error: str) -> None:
        self._load_worker = None
        self.failed.emit(error)
