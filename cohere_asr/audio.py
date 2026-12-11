# coding:utf-8
"""Read any audio or video file as 16 kHz mono samples, the model's input."""

import av
import numpy as np

SAMPLING_RATE = 16000


def load_audio(path: str) -> np.ndarray:
    """Samples on the file's own timeline: a video whose sound starts late gets leading silence,
    so subtitle times match the picture."""
    resampler = av.AudioResampler(format="flt", layout="mono", rate=SAMPLING_RATE)
    chunks = []
    with av.open(path) as container:
        lead = _seconds_before_audio_starts(container)
        if lead > 0:
            chunks.append(np.zeros(round(lead * SAMPLING_RATE), dtype=np.float32))
        for frame in container.decode(audio=0):
            chunks.extend(_resampled(resampler, frame))
        chunks.extend(_resampled(resampler, None))  # flush what the resampler buffered
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks).astype(np.float32, copy=False)


def _seconds_before_audio_starts(container) -> float:
    stream = container.streams.audio[0]
    if stream.start_time is None or container.start_time is None:
        return 0.0
    return float(stream.start_time * stream.time_base) - container.start_time / av.time_base


def _resampled(resampler: av.AudioResampler, frame) -> list:
    return [out.to_ndarray().reshape(-1) for out in resampler.resample(frame)]
