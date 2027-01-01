# coding:utf-8
"""Render subtitle lines as SRT, VTT, TXT, LRC, ASS or SMI files; ASS and LRC can also time every word.
Each line can show its original text, its translation, or both on two lines."""

import os
import re
import tempfile
from dataclasses import dataclass, field, replace
from enum import Enum
from html import escape
from typing import Callable, Dict, List, Mapping, Optional, Tuple

from .subtitle_readers import is_subtitle_file
from .timecode import split_time
from .transcript import SubtitleLine, Transcript


class SubtitleText(Enum):
    ORIGINAL = "original"
    TRANSLATION = "translation"  # a line not yet translated keeps its original text
    BOTH = "both"  # the original, with its translation as a second line


@dataclass(frozen=True)
class ExportOptions:
    formats: List[str]
    output_dir: Optional[str] = None  # None: next to each source file
    encoding: str = "utf-8"
    renderers: Mapping[str, "Renderer"] = field(default_factory=lambda: RENDERERS)  # or WORD_TIMED_RENDERERS
    text: SubtitleText = SubtitleText.ORIGINAL
    # Output paths without extension that the user chose, by source path; the others are named after their source.
    chosen_base_paths: Mapping[str, str] = field(default_factory=dict)


def write_subtitles(transcripts: List[Transcript], options: ExportOptions,
                    named_among: Optional[List[Transcript]] = None) -> List[str]:
    """Write every transcript in every format, replacing files of the same name; returns the paths written.
    Output names are made unique over `named_among` (default: `transcripts`)."""
    written = []
    for transcript, path, subtitle_format in _planned_files(transcripts, options, named_among or transcripts):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        shown = _with_text(_without_empty_lines(transcript), options.text)
        _replace_file(path, options.renderers[subtitle_format](shown), options.encoding)
        written.append(path)
    return written


def existing_targets(transcripts: List[Transcript], options: ExportOptions,
                     named_among: Optional[List[Transcript]] = None) -> List[str]:
    """The files that `write_subtitles` would replace."""
    planned = _planned_files(transcripts, options, named_among or transcripts)
    return [path for _, path, _ in planned if os.path.exists(path)]


def _planned_files(transcripts: List[Transcript], options: ExportOptions,
                   named_among: List[Transcript]) -> List[Tuple[Transcript, str, str]]:
    base_of = output_base_paths(options, named_among)
    return [(transcript, f"{base_of[transcript.source_path]}.{subtitle_format}", subtitle_format)
            for transcript in transcripts
            for subtitle_format in options.formats]


def output_base_paths(options: ExportOptions, named_among: List[Transcript]) -> Dict[str, str]:
    """Each source path's output path without extension."""
    sources = [transcript.source_path for transcript in named_among]
    return {**dict(zip(sources, unique_base_paths(sources, options.output_dir))), **options.chosen_base_paths}


def _without_empty_lines(transcript: Transcript) -> Transcript:
    # Clearing a line's text in the results table is how a user deletes it.
    kept = [line for line in transcript.lines if line.text.strip()]
    return replace(transcript, lines=kept)


def _with_text(transcript: Transcript, text: SubtitleText) -> Transcript:
    """The lines as the renderers should show them: a translation left on a line is shown as its second line."""
    return replace(transcript, lines=[TEXT_CHOICES[text](line) for line in transcript.lines])


def _original_only(line: SubtitleLine) -> SubtitleLine:
    return replace(line, translation="")


def _translation_only(line: SubtitleLine) -> SubtitleLine:
    if not line.translation:
        return line
    # The words time the original text, so a karaoke translation is spread evenly over the line instead.
    return replace(line, text=line.translation, words=[], translation="")


TEXT_CHOICES: Dict[SubtitleText, Callable[[SubtitleLine], SubtitleLine]] = {
    SubtitleText.ORIGINAL: _original_only,
    SubtitleText.TRANSLATION: _translation_only,
    SubtitleText.BOTH: lambda line: line,
}


def _replace_file(path: str, text: str, encoding: str) -> None:
    # Written beside the target first, so a failed write (a full disk) leaves the old file whole.
    handle, partial_path = tempfile.mkstemp(dir=os.path.dirname(path), prefix=os.path.basename(path), suffix=".partial")
    try:
        with open(handle, "w", encoding=encoding, newline="\n") as partial_file:
            partial_file.write(text)
        os.replace(partial_path, path)
    finally:
        if os.path.exists(partial_path):
            os.remove(partial_path)


def unique_base_paths(source_paths: List[str], output_dir: Optional[str]) -> List[str]:
    """Output paths without extension. Sources that share a name ("a/talk.wav", "b/talk.mp4") would
    overwrite each other in one output folder, so later ones get " (2)", " (3)", ... appended.
    An opened subtitle file is never written over: its own name counts as taken."""
    taken = {os.path.normcase(os.path.splitext(os.path.abspath(path))[0]) for path in source_paths if is_subtitle_file(path)}
    bases = []
    for source_path in source_paths:
        folder = output_dir or os.path.dirname(os.path.abspath(source_path))
        name = os.path.splitext(os.path.basename(source_path))[0]
        base, copy_number = os.path.join(folder, name), 2
        while os.path.normcase(base) in taken:
            base, copy_number = os.path.join(folder, f"{name} ({copy_number})"), copy_number + 1
        taken.add(os.path.normcase(base))
        bases.append(base)
    return bases


def to_srt(transcript: Transcript) -> str:
    return "\n".join(
        f"{index}\n{_clock(line.start, ',')} --> {_clock(line.end, ',')}\n{_both_lines(line)}\n"
        for index, line in enumerate(transcript.lines, start=1)
    )


def to_vtt(transcript: Transcript) -> str:
    cues = "\n".join(
        # WebVTT reads <...> as markup and & as an entity, so typed text is escaped to show as written.
        f"{_clock(line.start, '.')} --> {_clock(line.end, '.')}\n{escape(_both_lines(line), quote=False)}\n"
        for line in transcript.lines
    )
    return f"WEBVTT\nLanguage: {transcript.language}\n\n{cues}"


def to_txt(transcript: Transcript) -> str:
    return "".join(f"{_both_lines(line)}\n" for line in transcript.lines)


def to_lrc(transcript: Transcript) -> str:
    return _lrc_header(transcript) + "".join(
        f"[{_lrc_clock(line.start)}]{line.text}\n{_lrc_translation(line)}" for line in transcript.lines)


def to_word_timed_lrc(transcript: Transcript) -> str:
    """Enhanced LRC, as music players such as foobar2000 read it: a time before every word, and one at the end."""
    return _lrc_header(transcript) + "".join(
        f"[{_lrc_clock(line.start)}]" + "".join(f"<{_lrc_clock(start)}>{text}" for text, start in _timed_pieces(line))
        + f"<{_lrc_clock(line.end)}>\n{_lrc_translation(line)}"
        for line in transcript.lines
    )


def to_ass(transcript: Transcript) -> str:
    events = "".join(
        _ass_translation(line, line.start)
        + f"Dialogue: 0,{_ass_clock(line.start)},{_ass_clock(line.end)},Default,,0,0,0,,{_ass_text(line.text)}\n"
        for line in transcript.lines
    )
    return ASS_HEADER.format(title=_title(transcript), sung_colour=TEXT_COLOUR) + events


def to_karaoke_ass(transcript: Transcript) -> str:
    """Each word fills with the sung colour from its start (\\kf), and a line shows a moment before it is sung."""
    events, shown_until = [], 0.0
    for line in transcript.lines:
        shown_from = min(line.start, max(line.start - KARAOKE_LEAD_IN_SECONDS, shown_until))
        events.append(_ass_translation(line, shown_from)
                      + f"Dialogue: 0,{_ass_clock(shown_from)},{_ass_clock(line.end)},Default,,0,0,0,,"
                      f"{_karaoke_text(line, shown_from)}\n")
        shown_until = line.end
    return ASS_HEADER.format(title=_title(transcript), sung_colour=SUNG_COLOUR) + "".join(events)


def to_smi(transcript: Transcript) -> str:
    language = transcript.language
    body = "".join(_smi_cue(line, language) for line in transcript.lines)
    return SMI_TEMPLATE.format(title=escape(_title(transcript)), language=language, body=body)


Renderer = Callable[[Transcript], str]
RENDERERS: Dict[str, Renderer] = {
    "srt": to_srt,
    "vtt": to_vtt,
    "txt": to_txt,
    "lrc": to_lrc,
    "ass": to_ass,
    "smi": to_smi,
}
SUBTITLE_FORMATS: List[str] = list(RENDERERS)
# The same formats, with every word timed where the format can hold it, for karaoke.
WORD_TIMED_RENDERERS: Dict[str, Renderer] = {**RENDERERS, "lrc": to_word_timed_lrc, "ass": to_karaoke_ass}

KARAOKE_LEAD_IN_SECONDS = 0.6
# ASS colours are &HAABBGGRR. A karaoke word turns from the text colour to the sung colour as it is sung.
TEXT_COLOUR = "&H00FFFFFF"
SUNG_COLOUR = "&H0000D7FF"

ASS_HEADER = """[Script Info]
Title: {title}
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,20,{sung_colour},&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,1,0,2,20,20,20,1
Style: Translation,Arial,18,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,1,0,2,20,20,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

SMI_TEMPLATE = """<SAMI>
<HEAD>
<TITLE>{title}</TITLE>
<STYLE TYPE="text/css">
<!--
P {{ font-family: Arial; text-align: center; }}
.{language}CC {{ Name: {language}; lang: {language}; SAMIType: CC; }}
-->
</STYLE>
</HEAD>
<BODY>
{body}</BODY>
</SAMI>
"""


def _smi_cue(line: SubtitleLine, language: str) -> str:
    start_ms = round(line.start * 1000)
    end_ms = round(line.end * 1000)
    return (
        f"<SYNC Start={start_ms}><P Class={language}CC>{escape(line.text)}{_smi_translation(line)}\n"
        f"<SYNC Start={end_ms}><P Class={language}CC>&nbsp;\n"
    )


def _both_lines(line: SubtitleLine) -> str:
    return f"{line.text}\n{line.translation}" if line.translation else line.text


def _lrc_translation(line: SubtitleLine) -> str:
    # Lyrics plugins (foobar2000's among them) show a second line with the same time as the line's translation.
    return f"[{_lrc_clock(line.start)}]{line.translation}\n" if line.translation else ""


def _ass_translation(line: SubtitleLine, shown_from: float) -> str:
    # Written first, so players stack it at the bottom and the original line sits above it.
    if not line.translation:
        return ""
    return (f"Dialogue: 0,{_ass_clock(shown_from)},{_ass_clock(line.end)},Translation,,0,0,0,,"
            f"{_ass_text(line.translation)}\n")


def _smi_translation(line: SubtitleLine) -> str:
    return f"<br>{escape(line.translation)}" if line.translation else ""


def _lrc_header(transcript: Transcript) -> str:
    return f"[ti:{_title(transcript)}]\n[la:{transcript.language}]\n\n"


def _karaoke_text(line: SubtitleLine, shown_from: float) -> str:
    pieces = _timed_pieces(line)
    ends = [start for _, start in pieces[1:]] + [line.end]
    wait = f"{{\\k{_centis(shown_from, pieces[0][1])}}}" if pieces[0][1] > shown_from else ""
    return wait + "".join(f"{{\\kf{_centis(start, end)}}}{_ass_text(text)}" for (text, start), end in zip(pieces, ends))


def _timed_pieces(line: SubtitleLine) -> List[Tuple[str, float]]:
    """Each word of the line with its start. A line whose text or times were edited no longer matches
    its words, so its text is spread evenly over its time instead."""
    if _words_still_fit(line):
        pieces = [(word.text, word.start) for word in line.words]
    else:
        # Spaced text spreads by word; Chinese and Japanese, written without spaces, by character.
        texts = re.findall(r"\s*\S+", line.text) if " " in line.text else list(line.text)
        step = (line.end - line.start) / len(texts)
        pieces = [(text, line.start + index * step) for index, text in enumerate(texts)]
    return [(pieces[0][0].lstrip(), pieces[0][1])] + pieces[1:]


def _words_still_fit(line: SubtitleLine) -> bool:
    return bool(line.words) and "".join(word.text for word in line.words).strip() == line.text \
        and abs(line.words[0].start - line.start) < 0.01 and abs(line.words[-1].end - line.end) < 0.01


def _centis(start: float, end: float) -> int:
    # Rounded from the times themselves, so many short words do not drift from the song.
    return max(round(end * 100) - round(start * 100), 0)


def _title(transcript: Transcript) -> str:
    return os.path.splitext(os.path.basename(transcript.source_path))[0]


def _clock(seconds: float, decimal_mark: str) -> str:
    hours, minutes, whole, millis = split_time(seconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole:02d}{decimal_mark}{millis:03d}"


def _ass_clock(seconds: float) -> str:
    hours, minutes, whole, centis = split_time(seconds, 100)
    return f"{hours:d}:{minutes:02d}:{whole:02d}.{centis:02d}"


def _lrc_clock(seconds: float) -> str:
    hours, minutes, whole, centis = split_time(seconds, 100)
    return f"{hours * 60 + minutes:02d}:{whole:02d}.{centis:02d}"


def _ass_text(text: str) -> str:
    # ASS reads braces as override tags and "\N" as a line break.
    return text.replace("{", "(").replace("}", ")").replace("\n", "\\N")
