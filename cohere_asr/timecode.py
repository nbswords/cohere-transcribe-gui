# coding:utf-8
"""Split a time in seconds into clock parts, the one rounding rule every time display uses."""

from typing import NamedTuple


class ClockParts(NamedTuple):
    hours: int
    minutes: int
    seconds: int
    fraction: int  # in 1/units of a second


def split_time(seconds: float, units: int) -> ClockParts:
    """Negative times count as zero; the fraction is rounded to 1/units of a second."""
    total = round(max(seconds, 0.0) * units)
    whole_seconds, fraction = divmod(total, units)
    minutes, secs = divmod(whole_seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return ClockParts(hours, minutes, secs, fraction)
