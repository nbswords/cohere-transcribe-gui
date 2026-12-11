# coding:utf-8
"""Convert Cohere's word alignment output into `TimedWord`s.

The aligner leaves out words it cannot time, including punctuation-only
tokens (Chinese and Japanese commas and full stops). Those are glued back
onto the preceding word (or, before the first timed word, onto that word) so
subtitles keep the transcript's text, and each word keeps the space the
transcript had before it.
"""

from typing import List

from .transcript import TimedWord


def words_from_alignment(alignment: dict, offset_seconds: float) -> List[TimedWord]:
    words = [
        TimedWord(
            start=offset_seconds + chunk["timestamp"][0],
            end=offset_seconds + chunk["timestamp"][1],
            text=chunk["text"],
        )
        for chunk in alignment["chunks"]
    ]
    return attach_skipped_text(alignment["text"], words)


def attach_skipped_text(transcript: str, words: List[TimedWord]) -> List[TimedWord]:
    if not words:
        return words

    restored: List[TimedWord] = []
    cursor = 0
    for word in words:
        text = word.text.strip()
        found_at = transcript.find(text, cursor)
        if found_at < 0:
            restored.append(word.with_text(" " + text))
            continue
        skipped = transcript[cursor:found_at]
        cursor = found_at + len(text)
        if not restored:
            restored.append(word.with_text(skipped.lstrip() + text))
            continue
        if skipped.strip():
            restored[-1] = restored[-1].with_text(restored[-1].text + skipped.rstrip())
        space_before = " " if skipped[-1:].isspace() else ""
        restored.append(word.with_text(space_before + text))

    trailing = transcript[cursor:].rstrip()  # its leading space, if any, stays: "Good" + " morning"
    if trailing.strip():
        restored[-1] = restored[-1].with_text(restored[-1].text + trailing)
    return restored
