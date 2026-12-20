# coding:utf-8
"""Languages a subtitle can be translated into, and the names the model is given for them."""

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class TargetLanguage:
    code: str
    native_name: str  # shown in the app, so it needs no translation
    english_name: str  # put in the prompt: one prompt language for every target was as good as a Chinese one


TARGET_LANGUAGES: Dict[str, TargetLanguage] = {language.code: language for language in [
    TargetLanguage("zh-Hant", "繁體中文（台灣）", "Traditional Chinese (Taiwan)"),
    TargetLanguage("zh-Hans", "简体中文", "Simplified Chinese"),
    TargetLanguage("en", "English", "English"),
    TargetLanguage("ja", "日本語", "Japanese"),
    TargetLanguage("ko", "한국어", "Korean"),
    TargetLanguage("es", "Español", "Spanish"),
    TargetLanguage("fr", "Français", "French"),
    TargetLanguage("de", "Deutsch", "German"),
    TargetLanguage("it", "Italiano", "Italian"),
    TargetLanguage("pt", "Português", "Portuguese"),
    TargetLanguage("vi", "Tiếng Việt", "Vietnamese"),
]}
# For a system language with no entry above; English is the language most viewers can read next.
FALLBACK_TARGET = "en"
SIMPLIFIED_CHINESE_LOCALES = ("zh_CN", "zh_SG")


def target_for_locale(locale_name: str) -> str:
    """The target matching a system locale such as "ja_JP": a viewer most likely wants their own language.

    zh_CN and zh_SG write Simplified Chinese; zh_TW, zh_HK and zh_MO write Traditional.
    """
    if locale_name in SIMPLIFIED_CHINESE_LOCALES:
        return "zh-Hans"
    language = locale_name.split("_")[0]
    if language == "zh":
        return "zh-Hant"
    return language if language in TARGET_LANGUAGES else FALLBACK_TARGET

# The transcription languages, by the codes Cohere Transcribe 2.0 gives them.
SOURCE_NAMES_IN_ENGLISH = {
    "ar": "Arabic", "de": "German", "el": "Greek", "en": "English", "es": "Spanish", "fr": "French",
    "it": "Italian", "ja": "Japanese", "ko": "Korean", "nl": "Dutch", "pl": "Polish", "pt": "Portuguese",
    "vi": "Vietnamese", "zh": "Chinese",
}
