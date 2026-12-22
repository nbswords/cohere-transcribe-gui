# coding:utf-8
"""Run batches at a size that fits in the graphics memory left.

Other programs, or a card smaller than 8 GB, can leave too little memory for a full batch.
A batch that runs out is retried in halves rather than failing the files it held, and the
smaller size stays for the rest of the run, since the memory is not likely to come back.
"""

from dataclasses import dataclass
from typing import Callable, List, Optional

from .gpu import is_out_of_memory
from .shared_batches import BatchRunner
from .speech_chunks import AudioPiece
from .transcript import PieceTranscript


@dataclass
class MemoryFittingBatches:
    run_batch: BatchRunner
    pieces_per_batch: int
    release_memory: Callable[[], None]
    on_smaller_batches: Callable[[int], None]  # told the new number of pieces per batch

    def __call__(self, pieces: List[AudioPiece]) -> List[PieceTranscript]:
        transcripts: List[PieceTranscript] = []
        while len(transcripts) < len(pieces):
            part = pieces[len(transcripts):len(transcripts) + self.pieces_per_batch]
            part_transcripts = self._run_unless_out_of_memory(part)
            if part_transcripts is None:
                self._halve(len(part))
            else:
                transcripts.extend(part_transcripts)
        return transcripts

    def _run_unless_out_of_memory(self, part: List[AudioPiece]) -> Optional[List[PieceTranscript]]:
        try:
            return self.run_batch(part)
        except RuntimeError as error:
            if len(part) == 1 or not is_out_of_memory(error):
                raise
            return None

    def _halve(self, failed_size: int) -> None:
        # Outside the except block, so the failed batch's tensors are no longer referenced.
        self.release_memory()
        self.pieces_per_batch = failed_size // 2
        self.on_smaller_batches(self.pieces_per_batch)
