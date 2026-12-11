# coding:utf-8
"""Turn per-stage progress into one fraction for the whole batch, and estimate the time left."""

import time
from typing import Callable, Dict, Optional

from cohere_asr.progress import Stage

StageShares = Dict[Stage, float]

# Share of one file's time that each stage takes, measured on 10-14 minute recordings
# with the 2B model on a GPU. They only shape the bar; the estimate adapts as it goes.
STAGE_SHARES_WITH_VOICE_DETECTION: StageShares = {
    Stage.READING_AUDIO: 0.04, Stage.FINDING_SPEECH: 0.12, Stage.TRANSCRIBING: 0.84,
}
STAGE_SHARES_WITHOUT_VOICE_DETECTION: StageShares = {
    Stage.READING_AUDIO: 0.05, Stage.FINDING_SPEECH: 0.0, Stage.TRANSCRIBING: 0.95,
}
STAGE_ORDER = list(Stage)

# Estimates from the first moments swing wildly, so none is given until there is some history.
MIN_SECONDS_FOR_ESTIMATE = 3.0
MIN_FRACTION_FOR_ESTIMATE = 0.02


class BatchProgress:
    def __init__(self, file_count: int, stage_shares: StageShares, clock: Callable[[], float] = time.monotonic):
        self.file_count = file_count
        self.stage_shares = stage_shares
        self.clock = clock
        self.started = clock()
        self.fraction = 0.0
        # Files can be worked on side by side, so each keeps its own share done.
        self.file_fractions: Dict[int, float] = {}

    def update(self, file_index: int, stage: Stage, stage_fraction: float) -> float:
        """The share of the whole batch done; it never moves backwards."""
        stages_before = STAGE_ORDER[:STAGE_ORDER.index(stage)]
        file_fraction = sum(self.stage_shares[done] for done in stages_before)
        file_fraction += self.stage_shares[stage] * min(max(stage_fraction, 0.0), 1.0)
        return self._set_file_fraction(file_index, file_fraction)

    def finish_file(self, file_index: int) -> float:
        """Count a file as done, whether it succeeded or failed."""
        return self._set_file_fraction(file_index, 1.0)

    def _set_file_fraction(self, file_index: int, file_fraction: float) -> float:
        self.file_fractions[file_index] = max(self.file_fractions.get(file_index, 0.0), file_fraction)
        self.fraction = max(self.fraction, sum(self.file_fractions.values()) / self.file_count)
        return self.fraction

    def seconds_left(self) -> Optional[float]:
        """Time left at the pace so far, or None while there is too little to go on."""
        elapsed = self.clock() - self.started
        if elapsed < MIN_SECONDS_FOR_ESTIMATE or self.fraction < MIN_FRACTION_FOR_ESTIMATE:
            return None
        return elapsed * (1.0 - self.fraction) / self.fraction
