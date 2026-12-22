# coding:utf-8
"""Holds the loaded model and makes sure only one load runs at a time."""

import gc
from typing import Optional

from PySide6.QtCore import QObject, Signal

from cohere_asr.gpu import release_all_cached_memory
from cohere_asr.transcriber import CohereTranscriber, LoadOptions

from .workers import ModelLoadWorker


class ModelSession(QObject):
    loaded = Signal(object)  # CohereTranscriber
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.transcriber: Optional[CohereTranscriber] = None
        self.loaded_options: Optional[LoadOptions] = None  # what `transcriber` was loaded with
        self._load_worker: Optional[ModelLoadWorker] = None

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
        self.transcriber = None
        self.loaded_options = None
        gc.collect()
        release_all_cached_memory()

    def _on_loaded(self, transcriber: CohereTranscriber, options: LoadOptions) -> None:
        self._load_worker = None
        self.transcriber = transcriber
        self.loaded_options = options
        self.loaded.emit(transcriber)

    def _on_failed(self, error: str) -> None:
        self._load_worker = None
        self.failed.emit(error)
