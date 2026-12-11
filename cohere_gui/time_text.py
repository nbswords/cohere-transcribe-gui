# coding:utf-8
"""Show and read subtitle times as h:mm:ss.mmm in the editor."""

import re

from cohere_asr.timecode import split_time

from .i18n import tr

_TIME_PATTERN = re.compile(r"^\s*(?:(\d+):)?(\d{1,2}):(\d{1,2})(?:[.,](\d{1,3}))?\s*$")


def format_time(seconds: float) -> str:
    hours, minutes, secs, millis = split_time(seconds, 1000)
    return f"{hours}:{minutes:02d}:{secs:02d}.{millis:03d}"


def parse_time(text: str) -> float:
    """Seconds from "h:mm:ss.mmm" or "mm:ss.mmm"; raises ValueError for anything else."""
    match = _TIME_PATTERN.match(text)
    if not match:
        raise ValueError(text)
    hours, minutes, secs, fraction = match.groups()
    if int(minutes) > 59 or int(secs) > 59:
        raise ValueError(text)
    millis = int((fraction or "0").ljust(3, "0"))
    return int(hours or 0) * 3600 + int(minutes) * 60 + int(secs) + millis / 1000


def format_duration(seconds: float) -> str:
    """A rough length of time for people, such as "3 min 20 s"; seconds are dropped past an hour."""
    hours, minutes, secs, _ = split_time(seconds, 1)
    if hours:
        return tr("time.hours_minutes", hours=hours, minutes=minutes)
    if minutes:
        return tr("time.minutes_seconds", minutes=minutes, seconds=secs)
    return tr("time.seconds", seconds=secs)
