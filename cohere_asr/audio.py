# coding:utf-8
"""Read any audio or video file as 16 kHz mono samples, the model's input."""

import logging

import av
import numpy as np

SAMPLING_RATE = 16000

log = logging.getLogger(__name__)


def load_audio(path: str) -> np.ndarray:
    """Samples on the file's own timeline: a video whose sound starts late gets leading silence,
    so subtitle times match the picture."""
    resampler = av.AudioResampler(format="flt", layout="mono", rate=SAMPLING_RATE)
    chunks = []
    with av.open(path) as container:
        lead = _seconds_before_audio_starts(container)
        if lead > 0:
            chunks.append(np.zeros(round(lead * SAMPLING_RATE), dtype=np.float32))
        for frame in _decodable_frames(container):
            chunks.extend(_resampled(resampler, frame))
        chunks.extend(_resampled(resampler, None))  # flush what the resampler buffered
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks).astype(np.float32, copy=False)


def _decodable_frames(container):
    # Damaged data, or a tag the demuxer takes for audio (an APEv2 tag with a cover image at the end of
    # an MP3), is not the recording: it fails to decode, or a stray piece decodes as a frame in another
    # format than the audio's. Players skip both; failing the whole file over them would not.
    stream = container.streams.audio[0]
    audio_format = None
    skipped = 0
    for packet in container.demux(stream):
        try:
            frames = packet.decode()
        except av.error.InvalidDataError:
            skipped += 1
            continue
        for frame in frames:
            audio_format = audio_format or _format_of(frame)
            if _format_of(frame) == audio_format:
                yield frame
            else:
                skipped += 1
    if skipped:
        log.warning("skipped %d pieces of the file that are not its audio", skipped)


def _format_of(frame) -> tuple:
    return frame.sample_rate, frame.layout.name


def _seconds_before_audio_starts(container) -> float:
    stream = container.streams.audio[0]
    if stream.start_time is None or container.start_time is None:
        return 0.0
    return float(stream.start_time * stream.time_base) - container.start_time / av.time_base


def _resampled(resampler: av.AudioResampler, frame) -> list:
    return [out.to_ndarray().reshape(-1) for out in resampler.resample(frame)]
