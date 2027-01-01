# coding:utf-8
"""Score Ollama models on several language pairs through the app's own translation code.

Sentences go through `LineTranslator` exactly as subtitle lines do: numbered batches of 20, a misnumbered
batch redone line by line, an untranslated line asked for again. Each pair is scored with chrF against
FLORES+'s reference in the target language; also counted: lines left untranslated, characters in the
wrong Chinese script, misnumbered batches, and time.

usage: python benchmarks/translate.py <flores_plus_devtest_dir> <out.json> <sentences> <pairs> <model> [...]
  <pairs> is comma-separated source:target, e.g. ja:zh-Hant,en:ja. Sources are the app's transcription
  codes, targets its translation codes. The folder holds the FLORES+ devtest .jsonl files named below.
Results are saved after every model and pair; a rerun with the same out.json skips those already done.
"""

import json
import os
import re
import sys
import time
from functools import partial

import opencc
import sacrebleu

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from subtitle_translation.line_translator import NUMBERED_LINE, LineTranslator, numbered_lines  # noqa: E402
from subtitle_translation.ollama import OllamaClient  # noqa: E402

# FLORES+ file for each language code; Chinese as a source is read in Simplified script.
FLORES_FILES = {
    "ja": "jpn_Jpan", "ko": "kor_Hang", "en": "eng_Latn", "es": "spa_Latn", "zh": "cmn_Hans",
    "zh-Hans": "cmn_Hans", "zh-Hant": "cmn_Hant",
}
BATCH_PROMPT_START = "Translate each numbered line"

KANA, HANGUL, HAN, LATIN = (re.compile(pattern) for pattern in (
    r"[ぁ-ゖァ-ヺ]", r"[가-힣]", r"[一-鿿]", r"[A-Za-z]"))
# Letters a translation into the language must contain.
TARGET_SCRIPTS = {"ja": [KANA, HAN], "ko": [HANGUL], "zh-Hans": [HAN], "zh-Hant": [HAN], "en": [LATIN], "es": [LATIN]}
# Letters that show the source language was left in, unless the target writes them too.
SOURCE_SCRIPTS = {"ja": KANA, "ko": HANGUL, "zh": HAN}

# Converting a character to the other script changes it only if it belongs to one script alone.
OTHER_SCRIPT = {"zh-Hant": opencc.OpenCC("s2t"), "zh-Hans": opencc.OpenCC("t2s")}


def main():
    folder, out_path, count = sys.argv[1], sys.argv[2], int(sys.argv[3])
    pairs = [tuple(pair.split(":")) for pair in sys.argv[4].split(",")]
    models = sys.argv[5:]
    results = load_results(out_path)
    client = OllamaClient()
    for model in models:
        client.chat(model, "Hi")  # load it first, so loading from disk is not timed
        for source_language, target_language in pairs:
            if any(r["model"] == model and r["pair"] == f"{source_language}:{target_language}" for r in results):
                continue
            results.append(score(model, source_language, target_language, folder, count, client))
            print(json.dumps({key: value for key, value in results[-1].items() if key != "output"}), flush=True)
            save_results(out_path, results)
        client.release(model)


def score(model, source_language, target_language, folder, count, client):
    source = load_flores(folder, source_language, count)
    reference = load_flores(folder, target_language, count)
    chat = CountingChat(partial(client.chat, model))
    started = time.monotonic()
    output = LineTranslator(chat, source_language, target_language).translate(source)
    seconds = time.monotonic() - started
    return {
        "model": model,
        "pair": f"{source_language}:{target_language}",
        "chrf": round(sacrebleu.corpus_chrf(output, [reference]).score, 1),
        "untranslated": sum(left_untranslated(source_language, target_language, line, text)
                            for line, text in zip(output, source)),
        "wrong_script_share": wrong_script_share(target_language, output),
        "misnumbered_batches": f"{chat.misnumbered}/{chat.batches}",
        "seconds": round(seconds, 1),
        "output": output,
    }


def load_flores(folder, language, count):
    with open(os.path.join(folder, f"{FLORES_FILES[language]}.jsonl"), encoding="utf-8") as lines:
        rows = [json.loads(line) for line in lines]
    return [row["text"] for row in sorted(rows, key=lambda row: row["id"])][:count]


def load_results(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as results_file:
        return json.load(results_file)


def save_results(path, results):
    with open(path + ".partial", "w", encoding="utf-8") as out:
        json.dump(results, out, ensure_ascii=False, indent=1)
    os.replace(path + ".partial", path)


class CountingChat:
    """Passes prompts to the model, counting batch replies that came back misnumbered."""

    def __init__(self, chat):
        self.chat, self.batches, self.misnumbered = chat, 0, 0

    def __call__(self, prompt):
        reply = self.chat(prompt)
        if prompt.startswith(BATCH_PROMPT_START):  # a one-line prompt can hold a sentence that starts "1."
            # Only the last part: the earlier lines shown before it can start with a number of their own.
            lines_to_translate = prompt.rpartition("\n\n")[2].splitlines()
            line_count = sum(bool(NUMBERED_LINE.match(line)) for line in lines_to_translate)
            self.batches += 1
            self.misnumbered += numbered_lines(reply, line_count) is None
        return reply


def left_untranslated(source_language, target_language, translation, source_text):
    """Unchanged, without a letter of the target's script, or with letters only the source language writes."""
    if translation.strip() == source_text.strip():
        return True
    target_scripts = TARGET_SCRIPTS[target_language]
    if not any(script.search(translation) for script in target_scripts):
        return True
    source_script = SOURCE_SCRIPTS.get(source_language)
    return source_script is not None and source_script not in target_scripts and bool(source_script.search(translation))


def wrong_script_share(target_language, texts):
    """For a Chinese target, the share of Chinese characters written in the other script; else None."""
    converter = OTHER_SCRIPT.get(target_language)
    if converter is None:
        return None
    characters = [character for text in texts for character in text if HAN.match(character)]
    return round(sum(converter.convert(c) != c for c in characters) / max(1, len(characters)), 4)


if __name__ == "__main__":
    main()
