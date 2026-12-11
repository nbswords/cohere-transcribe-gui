"""Build the benchmark set from FLEURS test parquet: short clips + one long file per language."""
import io, json, os, sys
import numpy as np, pyarrow.parquet as pq, soundfile as sf

DATA = sys.argv[1]   # folder with <lang>/test/0000.parquet (downloaded data)
OUT = sys.argv[2]
LANGS = {"en_us": "en", "cmn_hans_cn": "zh", "ja_jp": "ja", "ko_kr": "ko", "es_419": "es"}
PER_LANG = 60
GAP = np.zeros(int(0.8 * 16000), dtype=np.float32)

manifest = []
for folder, code in LANGS.items():
    table = pq.read_table(os.path.join(DATA, folder, "test", "0000.parquet"),
                          columns=["id", "audio", "raw_transcription"]).to_pylist()
    seen, clips = set(), []
    for row in table:
        if row["id"] in seen:
            continue
        seen.add(row["id"])
        audio, rate = sf.read(io.BytesIO(row["audio"]["bytes"]), dtype="float32")
        assert rate == 16000 and audio.ndim == 1
        clips.append((row["id"], audio, row["raw_transcription"]))
        if len(clips) == PER_LANG:
            break
    os.makedirs(os.path.join(OUT, code), exist_ok=True)
    for clip_id, audio, ref in clips:
        path = os.path.join(OUT, code, f"{clip_id}.wav")
        sf.write(path, audio, 16000)
        manifest.append({"kind": "short", "lang": code, "path": os.path.relpath(path, OUT), "ref": ref, "seconds": len(audio) / 16000})
    long_audio = np.concatenate([part for _, audio, _ in clips for part in (audio, GAP)])
    long_path = os.path.join(OUT, f"long_{code}.wav")
    sf.write(long_path, long_audio, 16000)
    joiner = "" if code in ("zh", "ja") else " "
    manifest.append({"kind": "long", "lang": code, "path": os.path.relpath(long_path, OUT),
                     "ref": joiner.join(ref for _, _, ref in clips), "seconds": len(long_audio) / 16000})
    print(code, len(clips), "clips,", round(len(long_audio) / 16000 / 60, 1), "min long file")

with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as out:
    json.dump(manifest, out, ensure_ascii=False, indent=1)  # paths are relative to OUT
