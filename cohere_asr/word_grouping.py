# coding:utf-8
"""Group timed words into subtitle-sized lines.

Cohere Transcribe returns one transcript per audio piece plus word timings,
so lines are cut here: at sentence ends, pauses and length limits. Words
carry their own leading space (see timed_words), so lines join them as-is.
"""

from dataclasses import dataclass, replace
from enum import Enum
from typing import List, Tuple

from .transcript import SubtitleLine, TimedWord

SENTENCE_END_MARKS = (".", "?", "!", "。", "？", "！", "…")
CLAUSE_END_MARKS = (",", ";", ":", "，", "；", "：", "、")


@dataclass(frozen=True)
class SubtitleLineLimits:
    max_seconds: float = 7.0
    max_chars: int = 84
    max_silence_seconds: float = 0.8
    min_seconds_before_sentence_break: float = 1.0
    min_chars_before_clause_break: int = 42


class LineStyle(Enum):
    SPEECH = "speech"
    SONG = "song"


SPEECH_LIMITS_SPACED = SubtitleLineLimits()
# Chinese and Japanese pack more meaning per character, so lines are shorter.
SPEECH_LIMITS_UNSPACED = SubtitleLineLimits(max_chars=36, min_chars_before_clause_break=18)
# The aligner ends a held note early, so a sung line shows gaps that are no pause; only a long one
# breaks it (tested on Japanese and English songs: 0.8 s cut lines mid-word, 1.5 s kept them whole).
SONG_SILENCE_SECONDS = 1.5
LINE_LIMITS = {
    LineStyle.SPEECH: (SPEECH_LIMITS_SPACED, SPEECH_LIMITS_UNSPACED),
    LineStyle.SONG: (replace(SPEECH_LIMITS_SPACED, max_silence_seconds=SONG_SILENCE_SECONDS),
                     replace(SPEECH_LIMITS_UNSPACED, max_silence_seconds=SONG_SILENCE_SECONDS)),
}


def group_words_into_lines(words: List[TimedWord], style: LineStyle = LineStyle.SPEECH) -> List[SubtitleLine]:
    spaced_limits, unspaced_limits = LINE_LIMITS[style]
    limits = spaced_limits if _mostly_spaced(words) else unspaced_limits

    lines: List[List[TimedWord]] = []
    current: List[TimedWord] = []
    for word in words:
        if current and _is_natural_break(current, word, limits):
            lines.append(current)
            current = []
        elif current and _would_overflow(current, word, limits):
            finished, current = _split_at_last_punctuation(current)
            lines.append(finished)
        current.append(word)
    if current:
        lines.append(current)

    return [_to_line(line) for line in lines]


def _mostly_spaced(words: List[TimedWord]) -> bool:
    return sum(word.text.startswith(" ") for word in words[1:]) * 2 > len(words) - 1


def _is_natural_break(line: List[TimedWord], next_word: TimedWord, limits: SubtitleLineLimits) -> bool:
    last = line[-1]
    duration = last.end - line[0].start
    text_length = len(_join(line))
    rules = (
        next_word.start - last.end > limits.max_silence_seconds,
        _ends_with(last, SENTENCE_END_MARKS) and duration >= limits.min_seconds_before_sentence_break,
        _ends_with(last, CLAUSE_END_MARKS) and text_length >= limits.min_chars_before_clause_break,
    )
    return any(rules)


def _would_overflow(line: List[TimedWord], next_word: TimedWord, limits: SubtitleLineLimits) -> bool:
    text_length = len(_join(line + [next_word]))
    return next_word.end - line[0].start > limits.max_seconds or text_length > limits.max_chars


def _split_at_last_punctuation(line: List[TimedWord]) -> Tuple[List[TimedWord], List[TimedWord]]:
    """Cut an overlong line after its last punctuation, so words (and CJK terms) stay whole."""
    for index in range(len(line) - 1, 0, -1):
        if _ends_with(line[index - 1], SENTENCE_END_MARKS + CLAUSE_END_MARKS):
            return line[:index], line[index:]
    return line, []


def _ends_with(word: TimedWord, marks) -> bool:
    return word.text.strip().endswith(marks)


def _join(words: List[TimedWord]) -> str:
    return "".join(word.text for word in words).strip()


def _to_line(words: List[TimedWord]) -> SubtitleLine:
    return SubtitleLine(start=words[0].start, end=words[-1].end, text=_join(words), words=words)
