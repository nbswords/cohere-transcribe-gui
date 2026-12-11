# coding:utf-8
"""Convert Chinese transcripts between Simplified and Traditional characters."""

from enum import Enum
from typing import List

from .transcript import SubtitleLine


class ChineseScript(Enum):
    AS_IS = "as_is"
    SIMPLIFIED = "simplified"
    TRADITIONAL = "traditional"


# s2twp also swaps Mainland wording for Taiwan wording (视频 → 影片).
OPENCC_CONFIG = {
    ChineseScript.SIMPLIFIED: "t2s",
    ChineseScript.TRADITIONAL: "s2twp",
}


def convert_lines(lines: List[SubtitleLine], script: ChineseScript) -> List[SubtitleLine]:
    if script is ChineseScript.AS_IS:
        return lines
    import opencc

    converter = opencc.OpenCC(OPENCC_CONFIG[script])
    return [
        SubtitleLine(
            start=line.start,
            end=line.end,
            text=converter.convert(line.text),
            words=[word.with_text(converter.convert(word.text)) for word in line.words],
        )
        for line in lines
    ]
