# Which small model translates subtitles best, for each language?

How the app's recommended translation model was chosen, so anyone can check or repeat it.

## Background

The app can translate subtitles after transcribing them, or subtitles a user opens. It does not ship a
translation model: it sends the lines to [Ollama](https://ollama.com), a free program that runs language
models on the same computer, and the user can pick any model installed there. The app marks one model as
recommended. This page measures which small model to recommend, and whether the answer depends on the
language a user translates into.

**How the app translates.** Subtitle lines go to the model 20 at a time, numbered, with an instruction to
return one numbered translation per line (`subtitle_translation/line_translator.py`). Two checks follow,
and this test counts what is left after them:

| Term | Meaning | Example from this test |
| --- | --- | --- |
| Misnumbered batch | The reply did not have exactly the lines 1 to 20, once each, for example because the model merged two lines. The app then translates that batch one line at a time, so no line is lost, but it is slower. | TranslateGemma misnumbered some batches (Appendix A, "Each model over all 12 pairs"). |
| Line left untranslated | A translation that is unchanged, has no letter of the target language's script, or still has letters only the source language writes (Japanese kana, Korean hangul). The app asks for such a line again on its own; this counts the lines still untranslated after that second try. | Qwen 3.5 4B, Korean into Traditional Chinese, returned 「소방 구조 대원들이 결국 오후 11 시 35 분까지 불을 껐다.」, still Korean. |

**What was measured.** 12 language pairs: into Traditional Chinese (the pair this app's author uses most)
from Japanese, Korean and English; into English from Japanese, Korean, Chinese and Spanish; out of
English into Japanese, Korean, Spanish and Simplified Chinese; and Japanese into Simplified Chinese. Four
models that run in about 2 to 3.5 GB of graphics memory, each through Ollama with temperature 0 (so a
rerun gives the same output) and thinking turned off:

- `gemma4:e4b`: Google's Gemma 4 E4B (about 4.5 billion parameters in use, 8 billion stored).
- `translategemma:latest`: Google's TranslateGemma, a Gemma model trained further for translation (4 billion).
- `qwen3.5:4b`: Alibaba's Qwen 3.5, 4 billion parameters.
- `hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M`: Cohere's Tiny Aya Water, 3.35 billion parameters, its
  Asia-Pacific version.

All four ran through the app's own translation code, with the same prompt, on one RTX 4070 Ti (12 GB).
Tencent's Hy-MT3 1.8B, a translation-only model, was dropped before this run: its official Ollama
download ships a broken prompt template, so it answered with unrelated text until the template was fixed
by hand, which users cannot be expected to do.

**Reference data.** The first 200 sentences of the [FLORES+](https://huggingface.co/datasets/openlanguagedata/flores_plus)
test split (devtest): Wikipedia-style sentences translated by professional translators into every
language, so every pair uses the same sentences. Its Traditional Chinese is labelled Taiwanese Mandarin,
so it rewards Taiwan wording. Chinese as a source language is its Simplified Chinese text.

**Metrics.**

- **chrF**: how many character sequences the translation shares with the reference translation, 0 to
  100, higher is better. It works for Chinese, Japanese and Korean, which do not separate words the way
  English does. A good translation can word things differently from the reference, so scores look low
  (20s into Chinese); they compare models on the same pair, not one pair with another.
- **Characters in the other Chinese script**: for a Chinese target, the share of characters that belong
  only to the other script (Simplified in Traditional output, or the reverse). It should be close to 0.
- **Significance**: for each pair, the highest-scoring model is compared with each other model sentence
  by sentence: on how many of the 200 sentences its chrF was higher, and how many lower. An exact sign
  test gives the chance of a split at least that uneven if the two models were equally good; below 0.05
  counts as a real difference. Sentences from the same article are not fully independent, so a p near
  0.05 is weaker evidence than it looks.
- **Minutes**: the time for all pairs, with the model already loaded.

## Result: Gemma 4 E4B for every target language

Gemma 4 E4B had the highest chrF in 11 of the 12 pairs (Appendix A, first table), and the highest mean
chrF for every target language (Appendix A, "Highest mean chrF for each target language"). In 6 of the
pairs it was ahead of every other model by more than chance (p < 0.05); in the others at least one model
was close enough to count as a tie. It also left 1 line untranslated over all 12 pairs and misnumbered
no batch, where the other models left 11 to 29 lines untranslated (Appendix A, "Each model over all 12
pairs").

So the answer does not depend on the target language: the app recommends Gemma 4 E4B for all of them.

The one pair it did not lead is Spanish into English, where Tiny Aya Water scored 61.8 against Gemma's
60.2, higher on 116 sentences and lower on 73 (p = 2.2e-03). That is a real but small lead on one pair
into a language where Gemma led or tied the other three, and Tiny Aya's license (CC-BY-NC) forbids
commercial use, so it is not recommended instead.

The other models' weak points, from the per-pair tables in Appendix A:

- **Qwen 3.5 4B** left 27 lines in Korean when translating Korean into Traditional Chinese, even after
  the second try.
- **TranslateGemma** tied Gemma on Japanese into Traditional Chinese (higher on 98 sentences, lower on
  102, p = 8.3e-01) but was behind it on most other pairs, and it is the only model that misnumbered
  batches.
- **Tiny Aya Water** was behind Gemma by more than chance on most pairs.

## What this does not decide

- **Pairs not measured.** The app offers 11 target languages and 14 source languages; 12 common pairs
  were tested. Gemma leading on every target tested makes it the best guess for the rest, but those are
  unverified.
- **Dialogue and lyrics.** FLORES sentences are written prose. Subtitles are short, spoken and often cut
  mid-sentence, which is harder; the ranking may differ there. Subtitle datasets with good reference
  translations are rare: the usual one, OpenSubtitles, has noisy references taken from films.
- **Each model's own prompt.** Every model got the app's prompt. TranslateGemma is trained on a prompt
  format of its own and may score higher with it; users of this app would see the scores measured here.
- **Larger models.** Only small models were tested. A larger model in Ollama may well translate better,
  and the app lets users pick one.
- **Other Tiny Aya versions.** Only the Asia-Pacific version (Water) was tested; Cohere publishes others.
- **Simplified first, then converted.** In an earlier exploratory run (a Chinese-language prompt, not
  part of these scripts), asking Gemma for Simplified Chinese and converting it with OpenCC scored no
  better than asking for Traditional directly, so the app asks for the target language directly.

## Run it yourself

FLORES+ is gated: accept its terms on Hugging Face and log in (`hf auth login`), then download these
devtest files into one folder: `jpn_Jpan`, `kor_Hang`, `eng_Latn`, `spa_Latn`, `cmn_Hans` and `cmn_Hant`
(each `devtest/<name>.jsonl`). With Ollama running and the models pulled:

```powershell
uv pip install --python .venv sacrebleu
.venv\Scripts\python benchmarks\translate.py <flores folder> results.json 200 ja:zh-Hant,ko:zh-Hant,en:zh-Hant,ja:zh-Hans,ja:en,ko:en,zh:en,es:en,en:ja,en:ko,en:es,en:zh-Hans gemma4:e4b translategemma:latest qwen3.5:4b hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M
.venv\Scripts\python -X utf8 benchmarks\translation_report.py <flores folder> results.json
```

The first command saves after every model and pair, so it can be stopped and run again to continue. The
second prints the tables below. Each model took about 20 minutes for all 12 pairs on the card above.

---

# Appendix A: generated by translation_report.py

## chrF by language pair (200 sentences each)

| Pair | gemma4:e4b | translategemma:latest | qwen3.5:4b | hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | Highest |
| --- | --- | --- | --- | --- | --- |
| ja → zh-Hant | 26.6 | 25.6 | 23.0 | 22.0 | gemma4:e4b |
| ko → zh-Hant | 25.4 | 23.8 | 20.5 | 22.6 | gemma4:e4b |
| en → zh-Hant | 33.8 | 30.8 | 30.7 | 27.4 | gemma4:e4b |
| ja → zh-Hans | 30.0 | 27.6 | 27.6 | 26.1 | gemma4:e4b |
| ja → en | 58.7 | 56.1 | 58.1 | 56.7 | gemma4:e4b |
| ko → en | 58.6 | 56.8 | 57.8 | 57.0 | gemma4:e4b |
| zh → en | 59.5 | 58.2 | 59.4 | 58.8 | gemma4:e4b |
| es → en | 60.2 | 60.5 | 60.0 | 61.8 | hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M |
| en → ja | 43.2 | 35.8 | 37.1 | 39.2 | gemma4:e4b |
| en → ko | 38.4 | 33.1 | 31.8 | 34.4 | gemma4:e4b |
| en → es | 56.6 | 56.4 | 54.7 | 55.8 | gemma4:e4b |
| en → zh-Hans | 38.9 | 35.2 | 38.1 | 35.4 | gemma4:e4b |
| Mean | 44.2 | 41.7 | 41.6 | 41.4 | |

## Each model over all 12 pairs

| Model | Highest chrF | Highest and ahead of every other model (p < 0.05) | Behind the highest model (p < 0.05) | Lines left untranslated | Misnumbered batches | Minutes |
| --- | --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 11 | 6 | 1 | 1 | 0/120 | 19 |
| translategemma:latest | 0 | 0 | 9 | 11 | 4/120 | 20 |
| qwen3.5:4b | 0 | 0 | 9 | 29 | 0/120 | 20 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 1 | 0 | 8 | 19 | 0/120 | 20 |

## Highest mean chrF for each target language

| Target | Pairs | Highest mean chrF | Next | Pairs it scored highest |
| --- | --- | --- | --- | --- |
| zh-Hant | 3 | gemma4:e4b (28.6) | translategemma:latest (26.7) | 3 of 3 |
| zh-Hans | 2 | gemma4:e4b (34.5) | qwen3.5:4b (32.9) | 2 of 2 |
| en | 4 | gemma4:e4b (59.2) | qwen3.5:4b (58.8) | 3 of 4 |
| ja | 1 | gemma4:e4b (43.2) | hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M (39.2) | 1 of 1 |
| ko | 1 | gemma4:e4b (38.4) | hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M (34.4) | 1 of 1 |
| es | 1 | gemma4:e4b (56.6) | translategemma:latest (56.4) | 1 of 1 |

## ja → zh-Hant

| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 26.6 | 0 | 0.5% | 0/10 | 94.5 |
| translategemma:latest | 25.6 | 1 | 0.5% | 1/10 | 132.8 |
| qwen3.5:4b | 23.0 | 1 | 1.3% | 0/10 | 185.7 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 22.0 | 8 | 1.3% | 0/10 | 271.3 |

gemma4:e4b against each other model, sentence by sentence:

| Other model | gemma4:e4b higher | Lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| translategemma:latest | 102 | 98 | 0 | 8.3e-01 (not significant) |
| qwen3.5:4b | 134 | 66 | 0 | 1.7e-06 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 145 | 55 | 0 | 1.5e-10 |

## ko → zh-Hant

| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 25.4 | 1 | 0.5% | 0/10 | 97.1 |
| translategemma:latest | 23.8 | 7 | 0.5% | 0/10 | 80.8 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 22.6 | 7 | 1.2% | 0/10 | 76.0 |
| qwen3.5:4b | 20.5 | 27 | 0.7% | 0/10 | 116.6 |

gemma4:e4b against each other model, sentence by sentence:

| Other model | gemma4:e4b higher | Lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| translategemma:latest | 121 | 77 | 2 | 2.2e-03 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 127 | 72 | 1 | 1.2e-04 |
| qwen3.5:4b | 129 | 70 | 1 | 3.5e-05 |

## en → zh-Hant

| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 33.8 | 0 | 0.6% | 0/10 | 106.3 |
| translategemma:latest | 30.8 | 0 | 0.5% | 0/10 | 80.6 |
| qwen3.5:4b | 30.7 | 0 | 0.7% | 0/10 | 81.6 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 27.4 | 0 | 3.8% | 0/10 | 72.2 |

gemma4:e4b against each other model, sentence by sentence:

| Other model | gemma4:e4b higher | Lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| translategemma:latest | 121 | 78 | 1 | 2.8e-03 |
| qwen3.5:4b | 117 | 83 | 0 | 1.9e-02 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 129 | 70 | 1 | 3.5e-05 |

## ja → zh-Hans

| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 30.0 | 0 | 0.0% | 0/10 | 89.8 |
| translategemma:latest | 27.6 | 0 | 0.0% | 1/10 | 125.7 |
| qwen3.5:4b | 27.6 | 0 | 0.0% | 0/10 | 127.4 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 26.1 | 2 | 0.2% | 0/10 | 166.3 |

gemma4:e4b against each other model, sentence by sentence:

| Other model | gemma4:e4b higher | Lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| translategemma:latest | 114 | 82 | 4 | 2.7e-02 |
| qwen3.5:4b | 116 | 79 | 5 | 9.8e-03 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 137 | 61 | 2 | 6.9e-08 |

## ja → en

| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 58.7 | 0 | – | 0/10 | 85.7 |
| qwen3.5:4b | 58.1 | 0 | – | 0/10 | 79.2 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 56.7 | 1 | – | 0/10 | 66.6 |
| translategemma:latest | 56.1 | 0 | – | 0/10 | 72.1 |

gemma4:e4b against each other model, sentence by sentence:

| Other model | gemma4:e4b higher | Lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| qwen3.5:4b | 114 | 83 | 3 | 3.2e-02 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 117 | 79 | 4 | 8.1e-03 |
| translategemma:latest | 121 | 76 | 3 | 1.7e-03 |

## ko → en

| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 58.6 | 0 | – | 0/10 | 85.5 |
| qwen3.5:4b | 57.8 | 0 | – | 0/10 | 78.1 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 57.0 | 0 | – | 0/10 | 94.1 |
| translategemma:latest | 56.8 | 0 | – | 0/10 | 77.5 |

gemma4:e4b against each other model, sentence by sentence:

| Other model | gemma4:e4b higher | Lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| qwen3.5:4b | 108 | 86 | 6 | 1.3e-01 (not significant) |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 110 | 82 | 8 | 5.1e-02 (not significant) |
| translategemma:latest | 116 | 78 | 6 | 7.7e-03 |

## zh → en

| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 59.5 | 0 | – | 0/10 | 87.3 |
| qwen3.5:4b | 59.4 | 1 | – | 0/10 | 81.0 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 58.8 | 1 | – | 0/10 | 72.2 |
| translategemma:latest | 58.2 | 1 | – | 0/10 | 74.1 |

gemma4:e4b against each other model, sentence by sentence:

| Other model | gemma4:e4b higher | Lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| qwen3.5:4b | 102 | 93 | 5 | 5.7e-01 (not significant) |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 104 | 93 | 3 | 4.8e-01 (not significant) |
| translategemma:latest | 111 | 82 | 7 | 4.4e-02 |

## es → en

| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 61.8 | 0 | – | 0/10 | 80.2 |
| translategemma:latest | 60.5 | 0 | – | 0/10 | 77.2 |
| gemma4:e4b | 60.2 | 0 | – | 0/10 | 89.4 |
| qwen3.5:4b | 60.0 | 0 | – | 0/10 | 83.3 |

hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M against each other model, sentence by sentence:

| Other model | hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M higher | Lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| translategemma:latest | 102 | 78 | 20 | 8.6e-02 (not significant) |
| gemma4:e4b | 116 | 73 | 11 | 2.2e-03 |
| qwen3.5:4b | 114 | 76 | 10 | 7.1e-03 |

## en → ja

| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 43.2 | 0 | – | 0/10 | 96.7 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 39.2 | 0 | – | 0/10 | 80.2 |
| qwen3.5:4b | 37.1 | 0 | – | 0/10 | 91.6 |
| translategemma:latest | 35.8 | 2 | – | 1/10 | 133.6 |

gemma4:e4b against each other model, sentence by sentence:

| Other model | gemma4:e4b higher | Lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 128 | 71 | 1 | 6.5e-05 |
| qwen3.5:4b | 142 | 58 | 0 | 2.6e-09 |
| translategemma:latest | 143 | 57 | 0 | 1.0e-09 |

## en → ko

| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 38.4 | 0 | – | 0/10 | 101.9 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 34.4 | 0 | – | 0/10 | 77.7 |
| translategemma:latest | 33.1 | 0 | – | 1/10 | 193.8 |
| qwen3.5:4b | 31.8 | 0 | – | 0/10 | 91.1 |

gemma4:e4b against each other model, sentence by sentence:

| Other model | gemma4:e4b higher | Lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 126 | 74 | 0 | 2.9e-04 |
| translategemma:latest | 143 | 56 | 1 | 5.8e-10 |
| qwen3.5:4b | 145 | 54 | 1 | 8.3e-11 |

## en → es

| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 56.6 | 0 | – | 0/10 | 95.9 |
| translategemma:latest | 56.4 | 0 | – | 0/10 | 83.4 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 55.8 | 0 | – | 0/10 | 75.6 |
| qwen3.5:4b | 54.7 | 0 | – | 0/10 | 94.3 |

gemma4:e4b against each other model, sentence by sentence:

| Other model | gemma4:e4b higher | Lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| translategemma:latest | 85 | 92 | 23 | 6.5e-01 (not significant) |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 102 | 86 | 12 | 2.7e-01 (not significant) |
| qwen3.5:4b | 119 | 69 | 12 | 3.3e-04 |

## en → zh-Hans

| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |
| --- | --- | --- | --- | --- | --- |
| gemma4:e4b | 38.9 | 0 | 0.0% | 0/10 | 85.9 |
| qwen3.5:4b | 38.1 | 0 | 0.0% | 0/10 | 78.1 |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 35.4 | 0 | 0.0% | 0/10 | 62.7 |
| translategemma:latest | 35.2 | 0 | 0.0% | 0/10 | 76.4 |

gemma4:e4b against each other model, sentence by sentence:

| Other model | gemma4:e4b higher | Lower | Equal | Sign test p |
| --- | --- | --- | --- | --- |
| qwen3.5:4b | 98 | 100 | 2 | 9.4e-01 (not significant) |
| hf.co/CohereLabs/tiny-aya-water-GGUF:Q4_K_M | 124 | 72 | 4 | 2.5e-04 |
| translategemma:latest | 123 | 75 | 2 | 7.9e-04 |
