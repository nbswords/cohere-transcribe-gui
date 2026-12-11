# coding:utf-8
"""Find the stretches of audio that hold speech, with Silero VAD."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, List

import numpy as np
import torch

from .audio import SAMPLING_RATE


@dataclass(frozen=True)
class VoiceDetection:
    """Silero VAD settings; see https://github.com/snakers4/silero-vad."""

    threshold: float = 0.5
    min_silence_ms: int = 1000
    speech_pad_ms: int = 300


def find_speech(audio: np.ndarray, settings: VoiceDetection, on_progress: Callable[[float], None]) -> List[dict]:
    """Speech regions as {"start", "end"} sample indexes; `on_progress` gets the share done, 0 to 1."""
    return _silero_vad().get_speech_timestamps_from_probs(
        speech_probabilities(audio, on_progress),
        sampling_rate=SAMPLING_RATE,
        threshold=settings.threshold,
        min_silence_duration_ms=settings.min_silence_ms,
        speech_pad_ms=settings.speech_pad_ms,
        audio_length_samples=len(audio),
    )


def speech_probabilities(audio: np.ndarray, on_progress: Callable[[float], None]) -> np.ndarray:
    """One speech probability per 32 ms frame, as silero's sequence model computes them.

    Silero's own `audio_forward` does the same in one call; the blocks are run here so
    long files can report progress. The sequence model is about four times faster than
    the frame-by-frame one and found the same speech in every benchmark file.
    """
    from silero_vad.sequence_vad import RATE_CONFIG, frame_blocks

    frame_samples, context_samples = RATE_CONFIG[SAMPLING_RATE]
    total_frames = max(1, -(-len(audio) // frame_samples))
    session = _sequence_model().session
    hidden = cell = np.zeros((1, 1, 128), dtype=np.float32)
    blocks, done = [], 0
    for block in frame_blocks(audio, frame_samples, context_samples, _sequence_model().max_frames):
        values, hidden, cell = session.run(["speech_probs", "hn", "cn"], {"input": block, "h": hidden, "c": cell})
        blocks.append(values.reshape(-1))
        done += len(block)
        on_progress(done / total_frames)
    return np.concatenate(blocks) if blocks else np.zeros(0, dtype=np.float32)


@lru_cache(maxsize=1)
def _sequence_model():
    return _silero_vad().load_silero_vad(sequence=True)


@lru_cache(maxsize=1)
def _silero_vad():
    # Importing silero_vad sets PyTorch to one thread for the whole process,
    # which would slow the model down several times on the CPU.
    threads = torch.get_num_threads()
    import silero_vad

    torch.set_num_threads(threads)
    return silero_vad
