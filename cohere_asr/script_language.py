# coding:utf-8
"""Best-effort language label for "Auto" mode.

Cohere Transcribe auto-detects the language but does not report which one,
while the app needs a label (Chinese character conversion, VTT/SMI headers).
The writing system that most of the transcript uses identifies most of the
supported languages. Latin-script text cannot be told apart this way, so it is
labelled undetermined, or Vietnamese when it has letters only Vietnamese uses.
"""

import re
from typing import Dict

# The BCP 47 code for "language not identified", which subtitle players accept.
UNDETERMINED_LANGUAGE = "und"

SCRIPT_PATTERNS = {
    "kana": re.compile(r"[぀-ヿ]"),
    "han": re.compile(r"[一-鿿]"),
    "hangul": re.compile(r"[가-힯]"),
    "arabic": re.compile(r"[؀-ۿ]"),
    "greek": re.compile(r"[Ͱ-Ͽ]"),
    "latin": re.compile(r"[A-Za-zÀ-ɏḀ-ỿ]"),
}
LANGUAGE_OF_SCRIPT = {"hangul": "ko", "arabic": "ar", "greek": "el"}

# Japanese prose is roughly a third to two thirds kana; Chinese text may borrow
# a stray の, so a few kana among many Han characters still mean Chinese.
MIN_KANA_SHARE_FOR_JAPANESE = 0.1

VIETNAMESE_ONLY_LETTERS = re.compile(r"[ăđơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.IGNORECASE)


def guess_language_from_text(text: str) -> str:
    counts = _script_counts(text)
    east_asian = counts["kana"] + counts["han"]
    others = {script: counts[script] for script in ("hangul", "arabic", "greek", "latin")}
    dominant = max(others, key=others.get)
    if east_asian > 0 and east_asian >= others[dominant]:
        return _japanese_or_chinese(counts)
    if others[dominant] == 0:
        return UNDETERMINED_LANGUAGE
    if dominant == "latin":
        return "vi" if VIETNAMESE_ONLY_LETTERS.search(text) else UNDETERMINED_LANGUAGE
    return LANGUAGE_OF_SCRIPT[dominant]


def _script_counts(text: str) -> Dict[str, int]:
    return {script: len(pattern.findall(text)) for script, pattern in SCRIPT_PATTERNS.items()}


def _japanese_or_chinese(counts: Dict[str, int]) -> str:
    kana_share = counts["kana"] / (counts["kana"] + counts["han"])
    return "ja" if kana_share >= MIN_KANA_SHARE_FOR_JAPANESE else "zh"
