# coding:utf-8
"""Score Ollama models on Japanese -> Traditional Chinese (Taiwan) through the app's own translation code.

Sentences go through `LineTranslator` exactly as subtitle lines do: numbered batches of 20, a misnumbered
batch redone line by line, an untranslated line asked for again. Scored with chrF against FLORES+'s
Taiwanese Mandarin reference; also counted: lines still in Japanese, Simplified characters in the output,
misnumbered batches, and time.

usage: python benchmarks/translate.py <flores_plus_devtest_dir> <out.json> <sentences> <model> [<model> ...]
The folder holds jpn_Jpan.jsonl and cmn_Hant.jsonl from openlanguagedata/flores_plus (devtest).
"""

import json
import os
import sys
import time
from functools import partial

import opencc
import sacrebleu

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from subtitle_translation.line_translator import JAPANESE_KANA, NUMBERED_LINE, LineTranslator, numbered_lines  # noqa: E402
from subtitle_translation.ollama import OllamaClient  # noqa: E402

TO_TRADITIONAL = opencc.OpenCC("s2t")
BATCH_PROMPT_START = "Translate each numbered line"


def load_flores(folder, language, count):
    with open(os.path.join(folder, f"{language}.jsonl"), encoding="utf-8") as lines:
        rows = [json.loads(line) for line in lines]
    return [row["text"] for row in sorted(rows, key=lambda row: row["id"])][:count]


class CountingChat:
    """Passes prompts to the model, counting batch replies that came back misnumbered."""

    def __init__(self, chat):
        self.chat, self.batches, self.misnumbered = chat, 0, 0

    def __call__(self, prompt):
        reply = self.chat(prompt)
        if prompt.startswith(BATCH_PROMPT_START):  # a one-line prompt can hold a sentence that starts "1."
            line_count = sum(bool(NUMBERED_LINE.match(line)) for line in prompt.splitlines())
            self.batches += 1
            self.misnumbered += numbered_lines(reply, line_count) is None
        return reply


def simplified_share(texts):
    """Share of Chinese characters that only Simplified Chinese writes."""
    characters = [c for text in texts for c in text if "一" <= c <= "鿿"]
    return sum(TO_TRADITIONAL.convert(c) != c for c in characters) / max(1, len(characters))


def score(model, source, reference, client):
    chat = CountingChat(partial(client.chat, model))
    started = time.monotonic()
    output = LineTranslator(chat, "ja", "zh-Hant").translate(source)
    seconds = time.monotonic() - started
    client.release(model)
    return {
        "model": model,
        "chrf": round(sacrebleu.corpus_chrf(output, [reference]).score, 1),
        "left_in_japanese": sum(bool(JAPANESE_KANA.search(text)) for text in output),
        "simplified_share": round(simplified_share(output), 4),
        "misnumbered_batches": f"{chat.misnumbered}/{chat.batches}",
        "seconds": round(seconds, 1),
        "output": output,
    }


def main():
    folder, out_path, count, models = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
    source, reference = load_flores(folder, "jpn_Jpan", count), load_flores(folder, "cmn_Hant", count)
    client, results = OllamaClient(), []
    for model in models:
        client.chat(model, "Hi")  # load it first, so loading from disk is not timed
        results.append(score(model, source, reference, client))
        print(json.dumps({key: value for key, value in results[-1].items() if key != "output"}, ensure_ascii=False))
    with open(out_path, "w", encoding="utf-8") as out:
        json.dump(results, out, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
