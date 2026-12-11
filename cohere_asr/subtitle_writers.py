# coding:utf-8
"""Render subtitle lines as SRT, VTT, TXT, LRC, ASS or SMI files."""

import os
import tempfile
from dataclasses import dataclass, replace
from html import escape
from typing import Callable, Dict, List, Optional, Tuple

from .timecode import split_time
from .transcript import SubtitleLine, Transcript


@dataclass(frozen=True)
class ExportOptions:
    formats: List[str]
    output_dir: Optional[str] = None  # None: next to each source file
    encoding: str = "utf-8"


def write_subtitles(transcripts: List[Transcript], options: ExportOptions,
                    named_among: Optional[List[Transcript]] = None) -> List[str]:
    """Write every transcript in every format, replacing files of the same name; returns the paths written.
    Output names are made unique over `named_among` (default: `transcripts`)."""
    written = []
    for transcript, path, subtitle_format in _planned_files(transcripts, options, named_among or transcripts):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        _replace_file(path, RENDERERS[subtitle_format](_without_empty_lines(transcript)), options.encoding)
        written.append(path)
    return written


def existing_targets(transcripts: List[Transcript], options: ExportOptions,
                     named_among: Optional[List[Transcript]] = None) -> List[str]:
    """The files that `write_subtitles` would replace."""
    planned = _planned_files(transcripts, options, named_among or transcripts)
    return [path for _, path, _ in planned if os.path.exists(path)]


def _planned_files(transcripts: List[Transcript], options: ExportOptions,
                   named_among: List[Transcript]) -> List[Tuple[Transcript, str, str]]:
    sources = [transcript.source_path for transcript in named_among]
    base_of = dict(zip(sources, unique_base_paths(sources, options.output_dir)))
    return [(transcript, f"{base_of[transcript.source_path]}.{subtitle_format}", subtitle_format)
            for transcript in transcripts
            for subtitle_format in options.formats]


def _without_empty_lines(transcript: Transcript) -> Transcript:
    # Clearing a line's text in the results table is how a user deletes it.
    kept = [line for line in transcript.lines if line.text.strip()]
    return replace(transcript, lines=kept)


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
    overwrite each other in one output folder, so later ones get " (2)", " (3)", ... appended."""
    taken = set()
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
        f"{index}\n{_clock(line.start, ',')} --> {_clock(line.end, ',')}\n{line.text}\n"
        for index, line in enumerate(transcript.lines, start=1)
    )


def to_vtt(transcript: Transcript) -> str:
    cues = "\n".join(
        # WebVTT reads <...> as markup and & as an entity, so typed text is escaped to show as written.
        f"{_clock(line.start, '.')} --> {_clock(line.end, '.')}\n{escape(line.text, quote=False)}\n"
        for line in transcript.lines
    )
    return f"WEBVTT\nLanguage: {transcript.language}\n\n{cues}"


def to_txt(transcript: Transcript) -> str:
    return "".join(f"{line.text}\n" for line in transcript.lines)


def to_lrc(transcript: Transcript) -> str:
    header = f"[ti:{_title(transcript)}]\n[la:{transcript.language}]\n\n"
    return header + "".join(f"[{_lrc_clock(line.start)}]{line.text}\n" for line in transcript.lines)


def to_ass(transcript: Transcript) -> str:
    events = "".join(
        f"Dialogue: 0,{_ass_clock(line.start)},{_ass_clock(line.end)},Default,,0,0,0,,{_ass_text(line.text)}\n"
        for line in transcript.lines
    )
    return ASS_HEADER.format(title=_title(transcript)) + events


def to_smi(transcript: Transcript) -> str:
    language = transcript.language
    body = "".join(_smi_cue(line, language) for line in transcript.lines)
    return SMI_TEMPLATE.format(title=escape(_title(transcript)), language=language, body=body)


RENDERERS: Dict[str, Callable[[Transcript], str]] = {
    "srt": to_srt,
    "vtt": to_vtt,
    "txt": to_txt,
    "lrc": to_lrc,
    "ass": to_ass,
    "smi": to_smi,
}
SUBTITLE_FORMATS: List[str] = list(RENDERERS)

ASS_HEADER = """[Script Info]
Title: {title}
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,1,0,2,20,20,20,1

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
        f"<SYNC Start={start_ms}><P Class={language}CC>{escape(line.text)}\n"
        f"<SYNC Start={end_ms}><P Class={language}CC>&nbsp;\n"
    )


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
