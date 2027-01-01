# coding:utf-8
"""Translate subtitle lines in numbered batches, one translated line per source line.

A batch gives the model the lines around each one as context. A small model sometimes merges,
splits or renumbers lines; that batch is then translated line by line, so every translation stays
on its own subtitle's time. A line that comes back untranslated is asked for once more on its own.

A batch is also shown the one before it with its translations, so a name or a term keeps its translation from
batch to batch.

A line asked for on its own is still shown with the lines around it: many short lines mean nothing certain
without them (배 is a ship or a stomach, シコシコ a chewy noodle or something else entirely).

Long repeats ("あああ…") are shortened before they are sent: nobody needs them translated in full, and they
can make the model repeat itself without end. If it still does, that batch also goes line by line, and a
line that does it on its own is left without a translation.
"""

import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

from .chat import Chat, RunawayReply
from .languages import SOURCE_NAMES_IN_ENGLISH, TARGET_LANGUAGES

# Measured with 20: no batch of 300 sentences came back misnumbered with any of the three models tested.
LINES_PER_BATCH = 20
LINES_SHOWN_ON_EACH_SIDE = 5
NUMBERED_LINE = re.compile(r"^\s*(\d+)\s*[.．、:：)）]\s*(.*)$")
JAPANESE_KANA = re.compile(r"[ぁ-ゖァ-ヺ]{2,}")

# Five repeats still read as a drawn-out sound, and none of the sounds tested made the model loop at that length.
LETTERS_KEPT = 5
# A word said twice is how Japanese and Korean write such words (ドキドキ, 두근두근). Said five times, the model took
# some for a mere noise and spelled out a sound instead of the meaning.
WORDS_KEPT = 2
LONG_REPEAT = re.compile(r"(\D{1,8}?)\1{5,}")  # not digits: 1000000 must stay as it is


class TranslationStopped(Exception):
    pass


@dataclass(frozen=True)
class LineTranslator:
    chat: Chat
    source_language: str  # the transcript's language code; empty when not known
    target_language: str  # a key of TARGET_LANGUAGES

    def translate(self, texts: List[str], on_batch: Callable[[List[str]], None] = lambda translations: None,
                  should_stop: Callable[[], bool] = lambda: False) -> List[str]:
        """One translation per text, in order; "" for a line the model could not translate.

        `on_batch` gets each batch's translations as they are ready, so they survive a later failure. Raises TranslationStopped when asked to stop.
        """
        texts = [shortened_repeats(text) for text in texts]
        translations: List[str] = []
        for start in range(0, len(texts), LINES_PER_BATCH):
            if should_stop():
                raise TranslationStopped()
            positions = range(start, min(start + LINES_PER_BATCH, len(texts)))
            earlier = [pair for pair in list(zip(texts, translations))[-LINES_PER_BATCH:] if pair[1]]
            batch = self._translate_batch(texts, positions, earlier, should_stop)
            translations.extend(batch)
            on_batch(batch)
        return translations

    def _translate_batch(self, texts: List[str], positions: range, earlier: List[Tuple[str, str]],
                         should_stop: Callable[[], bool]) -> List[str]:
        translations = self._translate_together([texts[position] for position in positions], earlier)
        if translations is None:
            return self._translate_one_by_one(texts, positions, should_stop)
        return [self._translate_alone(texts, position) if self._looks_untranslated(texts[position], translation)
                else translation for position, translation in zip(positions, translations)]

    def _translate_together(self, texts: List[str], earlier: List[Tuple[str, str]]) -> Optional[List[str]]:
        # The earlier lines can be what makes the model fail, so the batch gets a second chance without them.
        prompts = [self._batch_prompt_after(earlier, texts)] if earlier else []
        for prompt in prompts + [self._batch_prompt(texts)]:
            translations = self._batch_reply(prompt, len(texts))
            if translations is not None:
                return translations
        return None

    def _batch_reply(self, prompt: str, count: int) -> Optional[List[str]]:
        try:
            return numbered_lines(self.chat(prompt), count)
        except RunawayReply:
            return None

    def _translate_one_by_one(self, texts: List[str], positions: range,
                              should_stop: Callable[[], bool]) -> List[str]:
        translations = []
        for position in positions:
            if should_stop():
                raise TranslationStopped()
            translations.append(self._translate_alone(texts, position))
        return translations

    def _translate_alone(self, texts: List[str], position: int) -> str:
        text = texts[position]
        # The lines around it can be what makes the model loop, so the line gets a second chance without them.
        return (self._one_line_reply(text, self._line_in_context_prompt(texts, position))
                or self._one_line_reply(text, self._line_prompt(text)))

    def _one_line_reply(self, text: str, prompt: str) -> str:
        """The translation of `text` in the reply to `prompt`; "" when the reply is no use."""
        try:
            translation = " ".join(self.chat(prompt).split())
        except RunawayReply:
            return ""
        return "" if _is_far_too_long(text, translation) else translation

    def _looks_untranslated(self, text: str, translation: str) -> bool:
        if not translation or _is_far_too_long(text, translation):
            return True
        if self.target_language.startswith(self.source_language or "?"):
            return False  # same language: a line may rightly stay as it was
        left_in_japanese = self.source_language == "ja" and bool(JAPANESE_KANA.search(translation))
        return left_in_japanese or translation.strip() == text.strip()

    def _batch_prompt(self, texts: List[str]) -> str:
        return f"{self._batch_instructions()}\n\n{_numbered(texts)}"

    def _batch_prompt_after(self, earlier: List[Tuple[str, str]], texts: List[str]) -> str:
        translated = "\n".join(f"{text} => {translation}" for text, translation in earlier)
        return (f"{self._batch_instructions()}\n\nEarlier lines and their translations, only for keeping names and "
                f"terms the same:\n{translated}\n\nLines to translate:\n{_numbered(texts)}")

    def _batch_instructions(self) -> str:
        return (f"Translate each numbered line below {self._direction()}. Keep the numbers. Write exactly one "
                "translated line for each numbered line, in the same order; do not merge or split lines. "
                "Output only the translations, with no notes.")

    def _line_in_context_prompt(self, texts: List[str], position: int) -> str:
        first = max(0, position - LINES_SHOWN_ON_EACH_SIDE)
        around = "\n".join(texts[first:position + LINES_SHOWN_ON_EACH_SIDE + 1])
        return (f"These are consecutive subtitle lines, for context only:\n{around}\n\n"
                f"Translate only the line below {self._direction()}, by what it means there. "
                f"Output only its translation, with no notes.\n\n{texts[position]}")

    def _line_prompt(self, text: str) -> str:
        return f"Translate this subtitle line {self._direction()}. Output only the translation, with no notes.\n\n{text}"

    def _direction(self) -> str:
        target = TARGET_LANGUAGES[self.target_language].english_name
        source = SOURCE_NAMES_IN_ENGLISH.get(self.source_language)
        return f"from {source} into {target}" if source else f"into {target}"


def _numbered(texts: List[str]) -> str:
    return "\n".join(f"{number}. {text}" for number, text in enumerate(texts, start=1))


def shortened_repeats(text: str) -> str:
    return LONG_REPEAT.sub(_shortened_repeat, text)


def _shortened_repeat(repeat: re.Match) -> str:
    repeated = repeat.group(1)
    return repeated * (LETTERS_KEPT if len(repeated) == 1 else WORDS_KEPT)


def _is_far_too_long(text: str, translation: str) -> bool:
    # Generous, as a few Chinese characters can take a whole English sentence.
    return len(translation) > 200 + 10 * len(text)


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
