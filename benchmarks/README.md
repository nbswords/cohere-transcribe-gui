# Benchmark: Cohere Transcribe 2.0 against Whisper

How the numbers in the main README were measured, so anyone can check or repeat them.

## Summary

- On 10 to 14 minute recordings, Cohere Transcribe 2.0 as this app runs it makes about a third to a tenth of
  Whisper large-v3's errors, and runs 12 times as fast (87× against 7× real time).
- On short clips the models are closer, but Cohere 2.0 still has the lowest error rate in every language.
- The app transcribes 300 short clips in 56 s, against 230 s for Whisper large-v3 and 86 s for large-v3-turbo.

## Method

- **Data**: the first 60 distinct clips of the [FLEURS](https://huggingface.co/datasets/google/fleurs) test split in
  English (en_us), Spanish (es_419), Mandarin (cmn_hans_cn), Japanese (ja_jp) and Korean (ko_kr), with their human
  reference transcripts.
- **Short**: each clip on its own (about 10 s each).
- **Long**: the same 60 clips joined into one 10 to 14 minute file per language, with 0.8 s of silence between clips.
  This is the subtitle use case, and it also tests how each tool cuts long audio.
- **Scoring**: word error rate (WER) for English and Spanish, after Whisper's text normalizers. Character error rate
  (CER) for Chinese, Japanese and Korean, ignoring punctuation and spacing, with Chinese converted to Simplified on
  both sides. Lower is better.
- **Speed**: audio length divided by wall-clock time on the long files, including audio decoding. One warm-up file
  runs first and is not timed. Higher is better. "300 short clips" is the wall-clock time for all short clips.
- **GPU memory**: the most memory in use while the setup ran, minus what was in use before it started.
- **Hardware**: one NVIDIA RTX 4070 Ti (12 GB), Windows 11, PyTorch 2.7.1 with CUDA 12.8, faster-whisper 1.1.1.
  The language is given to every model.

Setups:

| Setup | What it runs |
| --- | --- |
| `cohere-2.0-lists` | **The app as you use it**: this engine with its defaults (bfloat16, silence skipping off, verbatim), with all of a language's short clips sent as one list, so they share GPU batches. |
| `cohere-2.0`, `cohere-nano` | The same defaults, one file at a time. |
| `cohere-2.0-vad`, `cohere-nano-vad` | Silence skipping on (Silero VAD, threshold 0.5). It was the default in earlier development builds. |
| `whisper-*-defaults` | faster-whisper (float16) with its own defaults: beam 5, no VAD. |
| `whisper-*-vad` | The same with faster-whisper's VAD filter and word timestamps. |
| `whisper-*-oldgui` | The settings of the faster-whisper-GUI this app grew out of: beam 1, word timestamps, VAD threshold 0.2 with 2 s minimum silence, and its hallucination filters. |

## Results

Error rate, lower is better:

| Setup | en short | en long | es short | es long | zh short | zh long | ja short | ja long | ko short | ko long |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **cohere-2.0-lists** | 5.49% | **6.38%** | 2.72% | 3.45% | **7.58%** | 7.48% | **3.34%** | **4.42%** | **3.22%** | 3.36% |
| cohere-2.0 | **5.41%** | **6.38%** | 2.72% | 3.45% | **7.58%** | 7.48% | **3.34%** | **4.42%** | **3.22%** | 3.36% |
| cohere-2.0-vad | 5.49% | 6.70% | **2.65%** | **2.79%** | 8.02% | **7.29%** | 3.51% | 5.76% | 3.36% | **3.11%** |
| cohere-nano | 6.62% | 7.11% | 3.92% | 4.11% | 9.48% | 9.38% | 5.80% | 6.44% | 3.95% | 3.73% |
| cohere-nano-vad | 6.62% | 7.84% | 3.98% | 3.72% | 9.67% | 9.09% | 4.75% | 9.20% | 4.02% | 3.62% |
| whisper-large-v3-defaults | 7.43% | 19.55% | 4.45% | 20.04% | 7.87% | 44.90% | 4.89% | 36.10% | 4.31% | 33.83% |
| whisper-large-v3-vad | 7.92% | 68.58% | 4.11% | 15.86% | 7.92% | 11.81% | 4.99% | 19.62% | 3.80% | 22.29% |
| whisper-large-v3-oldgui | 7.59% | 68.42% | 4.31% | 4.64% | 7.97% | 11.66% | 6.10% | 23.76% | 3.87% | 14.21% |
| whisper-turbo-defaults | 7.03% | 12.20% | 4.31% | 4.31% | 9.04% | 10.64% | 5.26% | 13.58% | 4.71% | 17.68% |
| whisper-turbo-vad | 7.35% | 68.66% | 4.38% | 4.45% | 8.99% | 11.18% | 5.46% | 19.45% | 4.38% | 16.11% |
| whisper-turbo-oldgui | 6.95% | 68.50% | 4.31% | 4.38% | 9.33% | 9.04% | 5.46% | 21.33% | 4.17% | 16.84% |

Speed and resources:

| Setup | Speed on long files | Load (s) | GPU memory (MiB) | 300 short clips (s) |
| --- | --- | --- | --- | --- |
| **cohere-2.0-lists** | **87×** | 14.1 | 6103 | **56.3** |
| cohere-2.0 | 84× | 12.9 | 6195 | 368.4 |
| cohere-2.0-vad | 69× | 16.3 | 6443 | 404.9 |
| cohere-nano | **152×** | 7.9 | 2859 | 211.5 |
| cohere-nano-vad | 109× | 8.4 | 2623 | 229.1 |
| whisper-large-v3-defaults | 7× | 7.0 | 5518 | 229.5 |
| whisper-large-v3-vad | 16× | 8.8 | 5557 | 225.0 |
| whisper-large-v3-oldgui | 6× | 10.2 | 5635 | 277.3 |
| whisper-turbo-defaults | 48× | 4.1 | 2734 | 86.0 |
| whisper-turbo-vad | 51× | 5.9 | 2494 | 97.7 |
| whisper-turbo-oldgui | 25× | 9.6 | 2744 | 98.0 |

## What the numbers say

- **Long recordings**: Whisper's error rate on the long files is several times its short-clip rate. Without VAD it
  repeats or drops sentences as it carries context across 30-second windows; with faster-whisper's VAD the joined
  English file lost about two-thirds of its words (68% WER) in every Whisper setup that used it. Cohere's long-file error rate
  stays close to its short-clip rate.
- **Silence skipping**: turning it off improved 6 of the 10 Cohere 2.0 cells, most of all Japanese (long 5.76% to
  4.42%), and made long files faster overall (69× to 84×, though Spanish was slower). It was worse on Spanish short
  and long files and on Chinese and Korean long files. Because the detector can also drop
  quiet speech, it is off by default.
- **Many short files**: sending them as one list (`cohere-2.0-lists`) is 6.5 times faster than one at a time
  (`cohere-2.0`), because 16 pieces decode almost as fast as one. The app always does this.
- **nano** is the fastest setup and needs under 3 GB of GPU memory, at an error rate 0.4 to 2.5 points higher.

## Limits of this test

- FLEURS is read speech recorded in quiet rooms. Noisy audio, music, accents and spontaneous conversation can rank
  the models differently.
- The long files are joined clips from many speakers, not natural recordings.
- The Mandarin set uses Simplified characters and Mainland speakers. Taiwanese Mandarin was not tested.
- Whether either model saw FLEURS during training is not known.
- Each setup ran once. Timings of repeated runs varied by up to about 25%, so treat small speed differences as noise.
  The Cohere rows were measured on a later version of this app than the Whisper rows; the Whisper code did not change.

## Repeat it

The scripts need a few packages beyond the app's requirements:

```powershell
uv pip install --python .venv faster-whisper==1.1.1 pyarrow jiwer requests
```

Download the FLEURS test parquet files (`<lang>/test/0000.parquet` from the dataset's `refs/convert/parquet` revision)
into a folder, then run:

```powershell
.venv\Scripts\python benchmarks\prep.py <fleurs_folder> <bench_set>
.venv\Scripts\python benchmarks\run.py cohere-2.0-lists <bench_set> <results>   # once per setup
.venv\Scripts\python benchmarks\score.py <results>
```
