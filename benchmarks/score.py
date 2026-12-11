"""Score benchmark results: python score.py <results_dir> [configs...]"""
import glob, json, os, re, sys, unicodedata
import jiwer, opencc
from transformers.models.whisper.english_normalizer import BasicTextNormalizer, EnglishTextNormalizer

RESULTS = sys.argv[1]
ORDER = sys.argv[2:] or None
CHAR_LANGS = {"zh", "ja", "ko"}  # scored by character error rate
to_simplified = opencc.OpenCC("t2s")
english = EnglishTextNormalizer({})
basic = BasicTextNormalizer()


def normalise(text, lang):
    if lang == "en":
        return english(text)
    if lang in CHAR_LANGS:
        text = to_simplified.convert(text) if lang == "zh" else text
        text = unicodedata.normalize("NFKC", text).lower()
        return "".join(ch for ch in text if unicodedata.category(ch)[0] in "LN")
    return basic(text)


def error_rate(items, lang):
    refs = [normalise(i["ref"], lang) for i in items]
    hyps = [normalise(i["hyp"], lang) for i in items]
    if lang in CHAR_LANGS:
        return jiwer.cer(refs, hyps)
    return jiwer.wer(refs, hyps)


rows = {}
for path in glob.glob(os.path.join(RESULTS, "*.json")):
    data = json.load(open(path, encoding="utf-8"))
    if isinstance(data, dict) and "config" in data:  # other JSON in the folder (a manifest) is not a result
        rows[data["config"]] = data

configs = ORDER or sorted(rows)
langs = ["en", "es", "zh", "ja", "ko"]
print("Error rate (WER for en/es, CER for zh/ja/ko), lower is better")
print(f"{'config':20}" + "".join(f"{l+' short':>10}{l+' long':>10}" for l in langs))
for c in configs:
    res = rows[c]["results"]
    cells = []
    for lang in langs:
        for kind in ("short", "long"):
            items = [r for r in res if r["lang"] == lang and r["kind"] == kind]
            cells.append(f"{100 * error_rate(items, lang):9.2f}%" if items else f"{'-':>10}")
    print(f"{c:20}" + "".join(cells))

print("\nSpeed on the long files (audio seconds per wall second; higher is faster)")
print(f"{'config':20}{'load s':>8}{'VRAM MiB':>10}" + "".join(f"{l:>8}" for l in langs) + f"{'total':>9}{'short clips s':>15}")
for c in configs:
    d = rows[c]
    longs = {r["lang"]: r for r in d["results"] if r["kind"] == "long"}
    speed = [f"{longs[l]['seconds'] / longs[l]['wall']:7.0f}x" if l in longs else f"{'-':>8}" for l in langs]
    total = sum(r["seconds"] for r in longs.values()) / max(sum(r["wall"] for r in longs.values()), 1e-9)
    short_wall = sum(r["wall"] for r in d["results"] if r["kind"] == "short")
    print(f"{c:20}{d['load_seconds']:8.1f}{d['vram_peak_mib']:10d}" + "".join(speed) + f"{total:8.0f}x{short_wall:15.1f}")
