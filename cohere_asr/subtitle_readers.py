# coding:utf-8
"""Read existing SRT, VTT, ASS/SSA and LRC subtitles into a transcript, so they can be edited, translated
and exported like a transcription.

Files this app wrote read back as they were written: a two-line ASS or LRC keeps its translation on the
same line. Other multi-line cues are joined into one line, since a translation is made line by line.
"""

import os
import re
from typing import Callable, Dict, List, Tuple

from .transcript import SubtitleLine, Transcript

# Encodings tried after UTF-8, for older files: Japanese, then Traditional, then Simplified Chinese.
# A file that decodes in an earlier one is read in it, so a wrong guess shows as garbled text, never a crash.
LEGACY_ENCODINGS = ("cp932", "cp950", "gb18030")
# An LRC line has no end time; the last line stays this long.
LAST_LRC_LINE_SECONDS = 5.0
ASS_TRANSLATION_STYLE = "Translation"  # the style subtitle_writers gives a translation line


class UnreadableSubtitles(ValueError):
    """The file holds no subtitle line this reader understands."""


def read_subtitles(path: str) -> Transcript:
    extension = os.path.splitext(path)[1].lower()
    with open(path, "rb") as subtitle_file:
        text = _decoded(subtitle_file.read())
    lines = [line for line in READERS[extension](text) if line.text]
    if not lines:
        raise UnreadableSubtitles(path)
    lines.sort(key=lambda line: line.start)
    return Transcript(path, guess_language(line.text for line in lines), max(line.end for line in lines), lines)


def guess_language(texts) -> str:
    """The language code a subtitle's script points to, or empty when it does not say (most Latin scripts)."""
    joined = "".join(texts)
    for code, script in SCRIPT_LANGUAGES:
        if script.search(joined):
            return code
    return ""


# Kana is checked before Chinese characters, which Japanese also uses.
SCRIPT_LANGUAGES = [
    ("ja", re.compile(r"[ぁ-ゖァ-ヺ]")),
    ("ko", re.compile(r"[가-힣]")),
    ("zh", re.compile(r"[一-鿿]")),
    ("ar", re.compile(r"[؀-ۿ]")),
    ("el", re.compile(r"[Ͱ-Ͽ]")),
]


def _decoded(data: bytes) -> str:
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    for encoding in ("utf-8-sig",) + LEGACY_ENCODINGS:
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


# --- SRT and WebVTT -------------------------------------------------------------------------------

CUE_TIMES = re.compile(r"((?:\d+:)?\d{1,2}:\d{2}[.,]\d{1,3})\s*-->\s*((?:\d+:)?\d{1,2}:\d{2}[.,]\d{1,3})")
MARKUP = re.compile(r"<[^>]*>|\{\\[^}]*\}")  # <i>, <c.name>, <00:01.000> and SRT's {\an8}
VTT_ENTITIES = {"&lt;": "<", "&gt;": ">", "&nbsp;": " ", "&amp;": "&"}


def read_cues(text: str) -> List[SubtitleLine]:
    """SRT and WebVTT: blocks separated by blank lines, each with a "start --> end" line and its text."""
    lines = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("\r", "\n")):
        rows = block.strip("\n").split("\n")
        timing_row = next((index for index, row in enumerate(rows) if CUE_TIMES.search(row)), None)
        if timing_row is None:
            continue  # a WEBVTT header, a NOTE or STYLE block, or stray text
        start, end = CUE_TIMES.search(rows[timing_row]).groups()
        lines.append(SubtitleLine(_seconds(start), _seconds(end), _cue_text(rows[timing_row + 1:])))
    return lines


def _cue_text(rows: List[str]) -> str:
    text = " ".join(MARKUP.sub("", row).strip() for row in rows if row.strip())
    for entity, character in VTT_ENTITIES.items():
        text = text.replace(entity, character)
    return " ".join(text.split())


def _seconds(clock: str) -> float:
    parts = clock.replace(",", ".").split(":")
    hours = float(parts[0]) if len(parts) == 3 else 0.0
    return hours * 3600 + float(parts[-2]) * 60 + float(parts[-1])


# --- ASS and SSA ----------------------------------------------------------------------------------

ASS_OVERRIDE = re.compile(r"\{[^}]*\}")


def read_ass(text: str) -> List[SubtitleLine]:
    """Dialogue events; a Translation-style event becomes the translation of the line with the same end."""
    columns: List[str] = []
    originals: List[SubtitleLine] = []
    translations: Dict[float, str] = {}
    for row in text.splitlines():
        if row.startswith("Format:") and not columns and "Text" in row:
            columns = [name.strip().lower() for name in row[len("Format:"):].split(",")]
        elif row.startswith("Dialogue:") and columns:
            event = dict(zip(columns, (value.strip() for value in row[len("Dialogue:"):].split(",", len(columns) - 1))))
            start, end, words = _seconds(event["start"]), _seconds(event["end"]), _ass_plain(event.get("text", ""))
            if event.get("style") == ASS_TRANSLATION_STYLE:
                translations[end] = words
            else:
                originals.append(SubtitleLine(start, end, words))
    for line in originals:
        line.translation = translations.get(line.end, "")
    return originals


def _ass_plain(text: str) -> str:
    text = ASS_OVERRIDE.sub("", text).replace("\\N", " ").replace("\\n", " ").replace("\\h", " ")
    return " ".join(text.split())


# --- LRC ------------------------------------------------------------------------------------------

LRC_TIME = re.compile(r"\[(\d+):(\d{2}(?:\.\d+)?)\]")
LRC_WORD_TIME = re.compile(r"<\d+:\d{2}(?:\.\d+)?>")


def read_lrc(text: str) -> List[SubtitleLine]:
    """Each line lasts until the next time. A second line with the same time is that line's translation,
    which is how lyrics plugins show one."""
    timed = sorted(_lrc_entries(text), key=lambda entry: entry[0])
    starts = sorted({start for start, _ in timed})
    lines: Dict[float, SubtitleLine] = {}
    for start, words in timed:
        if start in lines:
            lines[start].translation = lines[start].translation or words
        elif words:
            later = [time for time in starts if time > start]
            lines[start] = SubtitleLine(start, later[0] if later else start + LAST_LRC_LINE_SECONDS, words)
    return list(lines.values())


def _lrc_entries(text: str) -> List[Tuple[float, str]]:
    entries = []
    for row in text.splitlines():
        times = LRC_TIME.findall(row)
        words = " ".join(LRC_WORD_TIME.sub("", LRC_TIME.sub("", row)).split())
        entries.extend((int(minutes) * 60 + float(seconds), words) for minutes, seconds in times)
    return entries


READERS: Dict[str, Callable[[str], List[SubtitleLine]]] = {
    ".srt": read_cues,
    ".vtt": read_cues,
    ".ass": read_ass,
    ".ssa": read_ass,
    ".lrc": read_lrc,
}
SUBTITLE_EXTENSIONS = tuple(READERS)


def is_subtitle_file(path: str) -> bool:
    return path.lower().endswith(SUBTITLE_EXTENSIONS)


def read_all(paths: List[str]) -> Tuple[List[Transcript], List[str]]:
    """The transcripts that could be read, and the paths that could not."""
    transcripts, failures = [], []
    for path in paths:
        try:
            transcripts.append(read_subtitles(path))
        except (OSError, UnreadableSubtitles):
            failures.append(path)
    return transcripts, failures
