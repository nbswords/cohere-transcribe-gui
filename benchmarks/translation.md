# Which small model translates Japanese subtitles into Traditional Chinese best?

How the app's recommended translation model was chosen, so anyone can check or repeat it.

## Background

The app can translate subtitles after transcribing them. It does not ship a translation model: it sends
the lines to [Ollama](https://ollama.com), a free program that runs language models on the same computer,
and the user can pick any model installed there. The app suggests one model as a starting point; this page
is why it suggests Gemma 4 E4B.

**How the app translates.** Subtitle lines go to the model 20 at a time, numbered, with an instruction to
return one numbered translation per line (`subtitle_translation/line_translator.py`). Two checks follow:

| Term | Meaning | Example from this test |
| --- | --- | --- |
| Misnumbered batch | The model's reply did not have exactly the lines 1 to 20, once each, for example because it merged two lines. That batch is then translated one line at a time. | None in this test: all three models kept the numbering in all 15 batches. |
| Line still in Japanese | A translation that still has two or more Japanese kana in a row. The app asks for that line again on its own; this column counts the lines that were still in Japanese after that second try. | 「洪水後の水位の上昇は數英尺，但…」, half translated. |

**What was measured.** Japanese to Traditional Chinese as written in Taiwan, the pair this app's author
uses most. Three models that run in about 2 to 3.5 GB of graphics memory, each through Ollama with
temperature 0 (so a rerun gives the same output) and thinking turned off:

- `gemma4:e4b`: Google's Gemma 4 E4B (about 4.5 billion parameters in use, 8 billion stored).
- `qwen3.5:4b`: Alibaba's Qwen 3.5, 4 billion parameters.
- `hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M`: Cohere's Tiny Aya Water, 3.35 billion parameters, its
  Asia-Pacific version.

All three ran through the app's own translation code, with the same prompt, on one RTX 4070 Ti (12 GB).
Tencent's Hy-MT3 1.8B, a translation-only model, was dropped before this run: its official Ollama
download ships a broken prompt template, so it answered with unrelated text until the template was fixed
by hand, which users cannot be expected to do.

**Reference data.** The first 300 sentences of the [FLORES+](https://huggingface.co/datasets/openlanguagedata/flores_plus)
test split (devtest): Wikipedia-style sentences translated by professional translators into every
language. Its Traditional Chinese is labelled Taiwanese Mandarin, so it rewards Taiwan wording. These are
the same sentences the FLEURS recordings in the transcription benchmark were read from.

**Metrics.**

- **chrF**: how many character sequences the translation shares with the reference translation, 0 to
  100, higher is better. It works for Chinese, which has no spaces between words. A good translation can
  word things differently from the reference, so scores look low (20s); they compare models, they do not
  grade one.
- **Simplified characters**: the share of Chinese characters that only Simplified Chinese uses, which
  should be close to 0 in Traditional Chinese.
- **Seconds**: the time for all 300 sentences, with the model already loaded.

## Result

Gemma 4 E4B had the highest chrF and translated faster than the other two (Appendix A). Compared
sentence by sentence, it scored higher than Qwen 3.5 4B on 200 of the 300 sentences and higher than
Tiny Aya Water on 223; an exact sign test puts the chance of splits this uneven at under one in a
million for both (Appendix A, second table). The sentences are not fully independent, since several come
from the same article, but the margin is far larger than that could explain.

Qwen 3.5 4B often answered with the Japanese sentence unchanged (seen in an exploratory run without the
second try, not part of these scripts). The app's second try fixes those lines,
which is why it ends with none left in Japanese, but the extra requests made it about twice as slow as
Gemma. Tiny Aya Water still left 10 lines in Japanese after the second try.

## What this does not decide

- **Other language pairs.** Only Japanese to Traditional Chinese was measured. The app suggests the same
  model for every target language, as the best small multilingual model tested, but that is unverified.
- **Dialogue and lyrics.** FLORES sentences are written prose. Subtitles are short, spoken and often cut
  mid-sentence, which is harder; the ranking may differ there.
- **Larger models.** Only small models, using about 2 to 3.5 GB of graphics memory, were tested. A
  larger model in Ollama may well translate better, and the app lets users pick one.
- **Simplified first, then converted.** In an earlier exploratory run (a Chinese-language prompt, not
  part of these scripts), asking Gemma for Simplified Chinese and converting it with OpenCC scored no
  better than asking for Traditional directly, so the app asks for the target language directly.

## Run it yourself

FLORES+ is gated: accept its terms on Hugging Face and log in (`hf auth login`), then download
`devtest/jpn_Jpan.jsonl` and `devtest/cmn_Hant.jsonl` into one folder. With Ollama running and the models
pulled:

```powershell
uv pip install --python .venv sacrebleu
.venv\Scripts\python benchmarks\translate.py <flores folder> results.json 300 gemma4:e4b qwen3.5:4b hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M
.venv\Scripts\python benchmarks\translation_report.py <flores folder> results.json
```

The second command prints the tables below.

---

# Appendix A: generated by translation_report.py

## Scores (300 sentences)

| Model | chrF | Lines still in Japanese | Simplified characters | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 26.0 | 1 | 0.5% | 0/15 | 139.8 |
| qwen3.5:4b | 22.3 | 0 | 1.1% | 0/15 | 270.0 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 20.6 | 10 | 1.4% | 0/15 | 302.1 |

## gemma4:e4b against each other model, sentence by sentence

| Other model | gemma4:e4b higher | gemma4:e4b lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| qwen3.5:4b | 200 | 100 | 0 | 8.0e-09 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 223 | 77 | 0 | 1.3e-17 |
