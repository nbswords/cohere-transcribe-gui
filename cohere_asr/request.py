# coding:utf-8
"""What the user asks of a transcription: language, transcript style, silence skipping, Chinese script and line style."""

from dataclasses import dataclass
from typing import Optional

from .chinese_script import ChineseScript
from .word_grouping import LineStyle

TRANSCRIPT_MODES = ("verbatim", "clean")


@dataclass(frozen=True)
class VoiceDetection:
    """Silero VAD settings; see https://github.com/snakers4/silero-vad."""

    threshold: float = 0.5
    min_silence_ms: int = 1000
    speech_pad_ms: int = 300


@dataclass(frozen=True)
class TranscriptionRequest:
    language: Optional[str] = None  # None: let the model detect it
    transcript_mode: str = "verbatim"
    # Off by default: the detector drops quiet and whispered speech, and the model does not make up
    # text in silence anyway. Without it, Japanese error rates fell (FLEURS long 5.8% -> 4.4%)
    # and long FLEURS files ran faster; Cohere's own
    # long-audio recipe also cuts at quiet points without a detector.
    voice_detection: Optional[VoiceDetection] = None
    chinese_script: ChineseScript = ChineseScript.AS_IS
    line_style: LineStyle = LineStyle.SPEECH
