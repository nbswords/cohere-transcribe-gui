# coding:utf-8
"""Cut repetition loops out of decoded text.

On long drawn-out sounds the decoder can repeat one short unit (ha, あ) hundreds of times.
Speech, digits and dashes rarely repeat one unit more than a few times in a row (no FLEURS
reference or Cohere transcript in five languages went past three), so the limit sits well above that.
"""

import re

MAX_REPEATS = 30
_LONGEST_REPEATED_UNIT = 4
_RUNAWAY = re.compile(r"(.{1,%d}?)\1{%d,}" % (_LONGEST_REPEATED_UNIT, MAX_REPEATS), re.DOTALL)


def trim_runaway_repeats(text: str) -> str:
    """A unit of up to four characters repeated more than MAX_REPEATS times keeps MAX_REPEATS."""
    return _RUNAWAY.sub(lambda match: match.group(1) * MAX_REPEATS, text)
