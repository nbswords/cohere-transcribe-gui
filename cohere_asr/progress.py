# coding:utf-8
"""What a transcription run reports while it works through its files."""

from enum import Enum
from typing import Protocol

from .transcript import Transcript


class Stage(Enum):
    READING_AUDIO = "reading_audio"
    FINDING_SPEECH = "finding_speech"
    TRANSCRIBING = "transcribing"


class Cancelled(Exception):
    """Ends a run whose `cancel_requested` said yes."""


class TranscriptionEvents(Protocol):
    """Receives a run's news; files are numbered by their place in the list given to the run."""

    def file_started(self, index: int, path: str) -> None: ...

    def stage_progress(self, index: int, stage: Stage, fraction: float) -> None: ...

    def file_done(self, index: int, transcript: Transcript) -> None: ...

    def file_failed(self, index: int, path: str, error: Exception) -> None: ...

    def memory_ran_short(self, pieces_per_batch: int) -> None: ...

    def cancel_requested(self) -> bool: ...
