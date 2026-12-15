# Benchmark: Cohere Transcribe 2.0 against Whisper

How the numbers in the main README were measured, so anyone can check or repeat them.

## Summary

- On 10 to 14 minute recordings, Cohere Transcribe 2.0 as this app runs it makes about a third to a tenth of
  Whisper large-v3's errors (run with the faster-whisper library at its defaults), and runs 12 times as fast
  (87× against 7× real time). Every Whisper setup tried, including tuned faster-whisper-GUI settings, made more
  errors than Cohere on every long file.
- On short clips the models are closer, but Cohere 2.0 still has the lowest error rate in every language.
- The app transcribes 300 short clips in 56 s, against 230 s for Whisper large-v3 and 86 s for large-v3-turbo.

## Method

- **Data**: the first 60 distinct clips of the [FLEURS](https://huggingface.co/datasets/google/fleurs) test split in
  English (en_us), Spanish (es_419), Mandarin (cmn_hans_cn), Japanese (ja_jp) and Korean (ko_kr), with their human
  reference transcripts.
- **Short**: each clip on its own (about 10 s each).
- **Long**: the same 60 clips joined into one 10 to 14 minute file per language, with 0.8 s of silence between clips.
  This is the subtitle use case, and it also tests how each tool cuts long audio.
- **Scoring**: word error rate (WER) for English and Spanish: the words substituted, deleted and inserted, divided by
  the number of words in the human transcript, after Whisper's text normalizers. It can exceed 100% when a model
  repeats itself. Chinese, Japanese and Korean put no spaces between words, so they use character error rate (CER),
  the same count over characters, ignoring punctuation and spacing, with Chinese converted to Simplified on both
  sides. Lower is better.
- **Speed**: audio length divided by wall-clock time on the long files, including audio decoding. One warm-up file
  runs first and is not timed. Higher is better. "300 short clips" is the wall-clock time for all short clips.
- **GPU memory**: the most memory in use while the setup ran, minus what was in use before it started.
- **Hardware**: one NVIDIA RTX 4070 Ti (12 GB), Windows 11, PyTorch 2.7.1 with CUDA 12.8, faster-whisper 1.1.1.
  The language is given to every model.

### What was compared

Two terms first:

- **faster-whisper** is the Python library most Whisper apps use to run Whisper. All Whisper rows below were run
  with this library directly (version 1.1.1, float16), by `run.py`, using OpenAI's Whisper models as converted
  for it: [Systran/faster-whisper-large-v3](https://huggingface.co/Systran/faster-whisper-large-v3) and
  [mobiuslabsgmbh/faster-whisper-large-v3-turbo](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo).
- **faster-whisper-GUI** is the desktop app by CheshireCC, built on that library, that this app grew out of. The
  app itself was not run. The "tuned faster-whisper-GUI settings" rows give the library the settings of a tuned
  faster-whisper-GUI setup (not its out-of-the-box defaults), to show what a carefully set up Whisper app gets.
- **Silence skipping (VAD)**: a voice activity detector finds the parts without speech and leaves them out before
  transcribing.

| Name in the tables | What it is |
| --- | --- |
| **Cohere 2.0 (this app)** | This app as you use it: Cohere Transcribe 2.0 with the app's defaults (bfloat16, no silence skipping, verbatim). Many short files are sent together so they share the GPU. |
| Cohere 2.0, one file at a time | The same, but each short file sent on its own. |
| Cohere 2.0 + silence skipping | The same with silence skipping on (Silero VAD, threshold 0.5), the default in early test builds of this app. |
| Cohere nano | The smaller Cohere Transcribe 2.0 nano model with the app's defaults. |
| Cohere nano + silence skipping | The same with silence skipping on. |
| Whisper large-v3, library defaults | faster-whisper with its own defaults: beam search 5, no silence skipping. **This is the Whisper row in the main README.** |
| Whisper large-v3 + silence skipping | The same with faster-whisper's silence skipping and word timestamps (needed for subtitles) turned on. |
| Whisper large-v3, tuned faster-whisper-GUI settings | faster-whisper with these settings: beam 1, word timestamps, silence skipping (threshold 0.2, 2 s minimum silence, 0.4 s padding), no text carried between 30-second windows, and stricter filters against made-up text (compression ratio 1.4, hallucination silence 0.5 s, no-speech 0.9). |
| Whisper large-v3-turbo, … | The same three for Whisper large-v3-turbo, a smaller, faster version of large-v3. |

## Results

🥇 marks the best result in each column (all of them when tied).

Error rate, lower is better. "Short" is the 60 clips one by one; "long" is the one joined file.

| | en short | en long | es short | es long | zh short | zh long | ja short | ja long | ko short | ko long |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Cohere 2.0 (this app)** | 5.49% | 🥇 **6.38%** | 2.72% | 3.45% | 🥇 **7.58%** | 7.48% | 🥇 **3.34%** | 🥇 **4.42%** | 🥇 **3.22%** | 3.36% |
| Cohere 2.0, one file at a time | 🥇 **5.41%** | 🥇 **6.38%** | 2.72% | 3.45% | 🥇 **7.58%** | 7.48% | 🥇 **3.34%** | 🥇 **4.42%** | 🥇 **3.22%** | 3.36% |
| Cohere 2.0 + silence skipping | 5.49% | 6.70% | 🥇 **2.65%** | 🥇 **2.79%** | 8.02% | 🥇 **7.29%** | 3.51% | 5.76% | 3.36% | 🥇 **3.11%** |
| Cohere nano | 6.62% | 7.11% | 3.92% | 4.11% | 9.48% | 9.38% | 5.80% | 6.44% | 3.95% | 3.73% |
| Cohere nano + silence skipping | 6.62% | 7.84% | 3.98% | 3.72% | 9.67% | 9.09% | 4.75% | 9.20% | 4.02% | 3.62% |
| Whisper large-v3, library defaults | 7.43% | 19.55% | 4.45% | 20.04% | 7.87% | 44.90% | 4.89% | 36.10% | 4.31% | 33.83% |
| Whisper large-v3 + silence skipping | 7.92% | 68.58% | 4.11% | 15.86% | 7.92% | 11.81% | 4.99% | 19.62% | 3.80% | 22.29% |
| Whisper large-v3, tuned faster-whisper-GUI settings | 7.59% | 68.42% | 4.31% | 4.64% | 7.97% | 11.66% | 6.10% | 23.76% | 3.87% | 14.21% |
| Whisper large-v3-turbo, library defaults | 7.03% | 12.20% | 4.31% | 4.31% | 9.04% | 10.64% | 5.26% | 13.58% | 4.71% | 17.68% |
| Whisper large-v3-turbo + silence skipping | 7.35% | 68.66% | 4.38% | 4.45% | 8.99% | 11.18% | 5.46% | 19.45% | 4.38% | 16.11% |
| Whisper large-v3-turbo, tuned faster-whisper-GUI settings | 6.95% | 68.50% | 4.31% | 4.38% | 9.33% | 9.04% | 5.46% | 21.33% | 4.17% | 16.84% |

Speed and resources. **Speed** compares with real time, the length of the audio itself: 1× would take 10 minutes
for a 10-minute file, and 87× takes about 7 seconds (an hour of audio in about 41 seconds). It is the audio length
divided by the time to read, decode and transcribe it (often called RTFx). **Load** is the time to load the model, not
counted in the speed.

| | Speed on long files (× real time) | Load (s) | GPU memory (MiB) | 300 short clips (s) |
| --- | --- | --- | --- | --- |
| **Cohere 2.0 (this app)** | 87× | 14.1 | 6103 | 🥇 **56.3** |
| Cohere 2.0, one file at a time | 84× | 12.9 | 6195 | 368.4 |
| Cohere 2.0 + silence skipping | 69× | 16.3 | 6443 | 404.9 |
| Cohere nano | 🥇 **152×** | 7.9 | 2859 | 211.5 |
| Cohere nano + silence skipping | 109× | 8.4 | 2623 | 229.1 |
| Whisper large-v3, library defaults | 7× | 7.0 | 5518 | 229.5 |
| Whisper large-v3 + silence skipping | 16× | 8.8 | 5557 | 225.0 |
| Whisper large-v3, tuned faster-whisper-GUI settings | 6× | 10.2 | 5635 | 277.3 |
| Whisper large-v3-turbo, library defaults | 48× | 🥇 **4.1** | 2734 | 86.0 |
| Whisper large-v3-turbo + silence skipping | 51× | 5.9 | 🥇 **2494** | 97.7 |
| Whisper large-v3-turbo, tuned faster-whisper-GUI settings | 25× | 9.6 | 2744 | 98.0 |

## What the numbers say

- **Long recordings**: Whisper's error rate on the long files is several times its short-clip rate. Without silence
  skipping it repeats or drops sentences as it carries context across 30-second windows; with faster-whisper's
  silence skipping, the joined English file lost about two-thirds of its words (68% WER) in every Whisper setup that
  used it, including the tuned faster-whisper-GUI settings. Cohere's long-file error rate
  stays close to its short-clip rate.
- **Silence skipping**: turning it off improved 6 of the 10 Cohere 2.0 cells, most of all Japanese (long 5.76% to
  4.42%), and made long files faster overall (69× to 84×, though Spanish was slower). It was worse on Spanish short
  and long files and on Chinese and Korean long files. Because the detector can also drop
  quiet speech, it is off by default.
- **Many short files**: sending them together (as this app does) is 6.5 times faster than one at a time,
  because 16 pieces decode almost as fast as one. The app always does this.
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
.venv\Scripts\python benchmarks\run.py <setup id> <bench_set> <results>   # once per setup
.venv\Scripts\python benchmarks\score.py <results>
```

The setup ids `run.py` takes, in the order of the tables above:

| Setup | Id |
| --- | --- |
| Cohere 2.0 (this app) | `cohere-2.0-lists` |
| Cohere 2.0, one file at a time | `cohere-2.0` |
| Cohere 2.0 + silence skipping | `cohere-2.0-vad` |
| Cohere nano | `cohere-nano` |
| Cohere nano + silence skipping | `cohere-nano-vad` |
| Whisper large-v3, library defaults | `whisper-large-v3-defaults` |
| Whisper large-v3 + silence skipping | `whisper-large-v3-vad` |
| Whisper large-v3, tuned faster-whisper-GUI settings | `whisper-large-v3-oldgui` |
| Whisper large-v3-turbo, the same three | `whisper-turbo-defaults`, `whisper-turbo-vad`, `whisper-turbo-oldgui` |
