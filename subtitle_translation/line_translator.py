# coding:utf-8
"""Translate subtitle lines in numbered batches, one translated line per source line.

A batch gives the model the lines around each one as context. A small model sometimes merges,
splits or renumbers lines; that batch is then translated line by line, so every translation stays
on its own subtitle's time. A line that comes back untranslated is asked for once more on its own.
"""

import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional

from .languages import SOURCE_NAMES_IN_ENGLISH, TARGET_LANGUAGES

# Measured with 20: no batch of 300 sentences came back misnumbered with any of the three models tested.
LINES_PER_BATCH = 20
NUMBERED_LINE = re.compile(r"^\s*(\d+)\s*[.．、:：)）]\s*(.*)$")
JAPANESE_KANA = re.compile(r"[ぁ-ゖァ-ヺ]{2,}")

Chat = Callable[[str], str]  # takes a prompt, returns the model's reply


class TranslationStopped(Exception):
    pass


@dataclass(frozen=True)
class LineTranslator:
    chat: Chat
    source_language: str  # the transcript's language code; empty when not known
    target_language: str  # a key of TARGET_LANGUAGES

    def translate(self, texts: List[str], on_progress: Callable[[int], None] = lambda done: None,
                  should_stop: Callable[[], bool] = lambda: False) -> List[str]:
        """One translation per text, in order. Raises TranslationStopped when asked to stop between batches."""
        translations: List[str] = []
        for start in range(0, len(texts), LINES_PER_BATCH):
            if should_stop():
                raise TranslationStopped()
            translations.extend(self._translate_batch(texts[start:start + LINES_PER_BATCH]))
            on_progress(len(translations))
        return translations

    def _translate_batch(self, texts: List[str]) -> List[str]:
        translations = numbered_lines(self.chat(self._batch_prompt(texts)), len(texts))
        if translations is None:
            translations = [self._translate_alone(text) for text in texts]
        return [self._retried_if_untranslated(text, translation) for text, translation in zip(texts, translations)]

    def _retried_if_untranslated(self, text: str, translation: str) -> str:
        return self._translate_alone(text) if self._looks_untranslated(text, translation) else translation

    def _translate_alone(self, text: str) -> str:
        return " ".join(self.chat(self._line_prompt(text)).split())

    def _looks_untranslated(self, text: str, translation: str) -> bool:
        if self.target_language.startswith(self.source_language or "?"):
            return False  # same language: a line may rightly stay as it was
        left_in_japanese = self.source_language == "ja" and bool(JAPANESE_KANA.search(translation))
        return left_in_japanese or translation.strip() == text.strip()

    def _batch_prompt(self, texts: List[str]) -> str:
        numbered = "\n".join(f"{number}. {text}" for number, text in enumerate(texts, start=1))
        return (f"Translate each numbered line below {self._direction()}. Keep the numbers. Write exactly one "
                "translated line for each numbered line, in the same order; do not merge or split lines. "
                f"Output only the translations, with no notes.\n\n{numbered}")

    def _line_prompt(self, text: str) -> str:
        return f"Translate this subtitle line {self._direction()}. Output only the translation, with no notes.\n\n{text}"

    def _direction(self) -> str:
        target = TARGET_LANGUAGES[self.target_language].english_name
        source = SOURCE_NAMES_IN_ENGLISH.get(self.source_language)
        return f"from {source} into {target}" if source else f"into {target}"


def numbered_lines(reply: str, count: int) -> Optional[List[str]]:
    """The reply's lines 1..count in order, or None when any is missing, repeated or out of range."""
    found: Dict[int, str] = {}
    for raw_line in reply.splitlines():
        match = NUMBERED_LINE.match(raw_line)
        if not match:
            continue
        number = int(match.group(1))
        if number in found or not 1 <= number <= count:
            return None
        found[number] = match.group(2).strip()
    return [found[number] for number in range(1, count + 1)] if len(found) == count else None
