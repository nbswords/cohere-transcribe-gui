# coding:utf-8
"""User settings, saved per user in the system's app-config folder.

Nothing is saved inside the program folder, so the repo stays free of
personal paths and anyone can run it from anywhere.
"""

import json
import os
from dataclasses import asdict, dataclass, field, fields
from typing import List

from PySide6.QtCore import QLocale, QStandardPaths

from cohere_asr.gpu import GPU
from cohere_asr.model_ids import COHERE_MODEL_NAMES
from cohere_asr.request import TranscriptionRequest
from cohere_asr.subtitle_writers import ExportOptions
from cohere_asr.transcriber import DEFAULT_PRECISION
from cohere_asr.voice_detection import VoiceDetection
from subtitle_translation.languages import target_for_locale
from subtitle_translation.recommendation import RECOMMENDED_MODEL

APP_FOLDER_NAME = "CohereTranscribeGUI"
SETTINGS_FILE_NAME = "settings.json"


@dataclass
class AppSettings:
    ui_language: str = "auto"  # "auto" or one of i18n.UI_LANGUAGES
    theme: str = "auto"  # "auto", "light" or "dark"
    cache_dir: str = ""  # empty: the default Hugging Face cache

    model: str = COHERE_MODEL_NAMES[0]  # a repo id, or a local folder
    device: str = GPU  # GPU or CPU
    precision: str = DEFAULT_PRECISION

    language: str = ""  # empty: detect automatically
    transcript_mode: str = TranscriptionRequest().transcript_mode
    use_voice_detection: bool = TranscriptionRequest().voice_detection is not None
    voice_threshold: float = VoiceDetection().threshold
    chinese_script: str = TranscriptionRequest().chinese_script.value
    line_style: str = TranscriptionRequest().line_style.value

    export_formats: List[str] = field(default_factory=lambda: ["srt"])
    output_dir: str = ""  # empty: next to each source file
    encoding: str = "utf-8"
    word_timing: bool = False
    subtitle_text: str = ExportOptions([]).text.value

    translation_target: str = field(default_factory=lambda: target_for_locale(QLocale.system().name()))
    translation_model: str = RECOMMENDED_MODEL


def settings_path() -> str:
    config_root = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericConfigLocation)
    return os.path.join(config_root, APP_FOLDER_NAME, SETTINGS_FILE_NAME)


# What a GPU choice was saved as when NVIDIA was the only graphics card supported.
DEVICE_NAME_BEFORE_MPS = "cuda"


def load_settings(path: str) -> AppSettings:
    """Saved settings over the defaults; unknown or missing keys are ignored."""
    try:
        with open(path, encoding="utf-8") as settings_file:
            saved = json.load(settings_file)
    except (OSError, ValueError):
        return AppSettings()
    if saved.get("device") == DEVICE_NAME_BEFORE_MPS:
        saved["device"] = GPU
    known = {item.name for item in fields(AppSettings)}
    return AppSettings(**{key: value for key, value in saved.items() if key in known})


def save_settings(settings: AppSettings, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as settings_file:
        json.dump(asdict(settings), settings_file, ensure_ascii=False, indent=2)
