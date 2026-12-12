<img src="cohere_gui/assets/app_icon.svg" alt="" width="96" align="right">

# Cohere Transcribe GUI

**English** | [繁體中文](README.zh-TW.md) | [简体中文](README.zh-CN.md)

A desktop app for Windows (and Linux, run from source) that turns audio and video into subtitles with the open
[Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) speech recognition model.
Everything runs on your own computer; nothing is uploaded.

This is an independent community project. It is not made or endorsed by Cohere.

![The Results page with a transcribed English recording](docs/images/results-en.png)

## Download and run

1. Open the [latest release](https://github.com/nbswords/cohere-transcribe-gui/releases/latest) and download
   **every** part of the same version: `CohereTranscribeGUI-…-cu128-part1of2.zip` and `…-part2of2.zip` (the name says how many parts there are).
   The app is too large for one GitHub download, so it comes in several ordinary .zip files; no extra software is needed.
2. Extract **every** part into the **same** folder, for example `C:\Apps`: right-click a part, choose
   **Extract All…**, type that folder as the destination, and repeat for each part. Each part holds a different
   share of the same `CohereTranscribeGUI` folder, so together they make the whole app.
3. Open the `CohereTranscribeGUI` folder and double-click **CohereTranscribeGUI.exe**.
   If Windows shows "Windows protected your PC", click **More info > Run anyway**: the app is not code-signed.
4. Add a file and press **Start**. The first time, the app downloads the model from Hugging Face
   (about 4.3 GB for the 2B model, 1 GB for nano), so the first start takes a while.

You need:

- Windows 10 or 11, 64-bit.
- An NVIDIA graphics card with at least 8 GB of memory for the 2B model (it uses about 6 GB), or 4 GB for nano,
  and an NVIDIA driver from version 570 on (CUDA 12.8). Without one, the app still runs on the CPU, but many
  times slower.
- About 13 GB of free disk space while installing: 3.2 GB for the download, 5.3 GB for the app and up to 4.3 GB
  for the model. The downloaded parts can be deleted once extracted, leaving about 10 GB.

## What it does

- Transcribes audio and video files (mp3, wav, m4a, flac, mp4, mkv, mov, …) in batches.
- Offers **Cohere Transcribe 2.0** (2B, that is 2 billion parameters: larger and most accurate)
  or **2.0 nano** (0.5B: smaller and faster), or a model folder on disk.
- Handles 14 languages: Arabic, Chinese, Dutch, English, French, German, Greek, Italian, Japanese, Korean,
  Polish, Portuguese, Spanish and Vietnamese, and can detect the language by itself.
- Offers two transcript styles: **verbatim** (keeps "uh", "um" and repeats) and **clean** (removes them).
- Times every word, then breaks lines at sentence ends, pauses and length limits, so subtitles read naturally.
- Can turn Chinese output into Traditional Chinese (Taiwan wording) or Simplified Chinese.
- Lets you fix text and times in a table before exporting.
- Exports **SRT, VTT, TXT, LRC, ASS and SMI**, as UTF-8. Choose UTF-8 with BOM only if an older
  player shows Chinese or Japanese subtitles as garbled characters.
- Has its interface in English, Traditional Chinese and Simplified Chinese.

It does not label speakers or translate: the model does neither.

## How to use it

![The Transcribe page](docs/images/transcribe-en.png)

The pages are in the bar on the left. Click the **≡** button at the top to show their names.

1. **Transcribe** (microphone icon): add files or a folder, or drag them onto the window. Pick the language and
   the transcript style, then press **Start**. The bar shows each stage and an estimate of the time left.
2. **Results & export** (pencil icon): pick a file to see its lines. Double-click a cell to fix its text or times.
   Tick the formats you want and export the current file or all of them. Subtitles are saved next to each source
   file unless you choose an output folder.
3. **Model** (robot icon): choose the model, the device (GPU or CPU) and the precision, then load or unload it.
   Pressing **Start** loads the chosen model if none is loaded.
4. **Settings** (gear icon, bottom left): interface language, light or dark theme, and where models are
   downloaded. A new interface language takes effect after you restart the app.

Settings are saved per user, in `%LOCALAPPDATA%\CohereTranscribeGUI\settings.json`, next to the log file `app.log`.
Models go in the standard Hugging Face cache (`%USERPROFILE%\.cache\huggingface\hub`) unless you choose another folder.

## Tips

- **Pick the language** when you know it. Automatic detection works, but a fixed language gives steadier results.
- **Skip silence** is off by default. Turning it on can save time on recordings with long silent stretches, but the
  silence detector can drop quiet or whispered speech. If it misses quiet speech, lower its threshold.
- On long laughter, singing or other drawn-out sounds, the model sometimes gets stuck repeating one sound. The app
  notices, transcribes that part again in two halves, and trims any leftover repeats. Such recordings take longer.
- Use **nano** on smaller graphics cards or when speed matters more than the last bit of accuracy.
- **Precision**: keep bfloat16. float16 is for older cards without bfloat16 (GTX 10 and 16 series, RTX 20 series);
  in our tests it was no more accurate.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| The model download fails or is very slow | Check the internet connection and press **Start** again; the download resumes. Where Hugging Face is blocked, use a mirror: run `setx HF_ENDPOINT https://hf-mirror.com` in a Command Prompt once, then start the app. |
| "CUDA out of memory" | Close other programs that use the graphics card, or switch to nano on the **Model** page. |
| The app only uses the CPU | Update the NVIDIA driver to version 570 or later. The **Model** page says when no usable GPU is found. |
| The progress bar stops for a while | Usually a stretch of laughter or repeated sound that is being transcribed again; it continues on its own. |
| Something else went wrong | Look in `%LOCALAPPDATA%\CohereTranscribeGUI\app.log`. When you open an issue, attach it after removing the names and folders of your files, which it lists. |

## Compared with Whisper

Measured on FLEURS (a public set of recordings of people reading sentences aloud) in five languages on one RTX 4070 Ti. Error rates are word error rates for English and
Spanish and character error rates for Chinese, Japanese and Korean; lower is better. See
[benchmarks/](benchmarks/README.md) for the method, every setup and the limits of the test.

| | Error rate, 10–14 min files (en / es / zh / ja / ko) | Speed on those files | 300 short clips |
| --- | --- | --- | --- |
| Whisper large-v3 (faster-whisper) | 19.5% / 20.0% / 44.9% / 36.1% / 33.8% | 7× real time | 230 s |
| Whisper large-v3-turbo | 12.2% / 4.3% / 10.6% / 13.6% / 17.7% | 48× | 86 s |
| **Cohere Transcribe 2.0 (this app)** | **6.4% / 3.5% / 7.5% / 4.4% / 3.4%** | **87×** | **56 s** |
| Cohere Transcribe 2.0 nano | 7.1% / 4.1% / 9.4% / 6.4% / 3.7% | 152× | |

On short clips the gap is smaller (Cohere 2.0: 5.5% / 2.7% / 7.6% / 3.3% / 3.2%; Whisper large-v3: 7.4% / 4.4% /
7.9% / 4.9% / 4.3%). On long files Whisper skipped or repeated whole sentences.

FLEURS is clean read speech; noisy audio, music and casual conversation can rank the models differently.

## Run from source

You need [uv](https://docs.astral.sh/uv/) (`winget install astral-sh.uv`) and git.

```powershell
git clone https://github.com/nbswords/cohere-transcribe-gui.git
cd cohere-transcribe-gui
.\setup_env.ps1                  # NVIDIA driver 570 or later
# .\setup_env.ps1 -Torch cu126   # older NVIDIA driver
# .\setup_env.ps1 -Torch cpu     # no NVIDIA graphics card
.\run_gui.ps1
```

On **Linux**, use the shell scripts instead (install uv with
`curl -LsSf https://astral.sh/uv/install.sh | sh`):

```bash
git clone https://github.com/nbswords/cohere-transcribe-gui.git
cd cohere-transcribe-gui
./setup_env.sh                    # NVIDIA driver 570 or later
# ./setup_env.sh --torch cu126    # older NVIDIA driver
# ./setup_env.sh --torch cpu      # no NVIDIA graphics card
./run_gui.sh
```

If the window does not open on an X11 desktop and the error names the "xcb" plugin, install Qt's system
library: `sudo apt install libxcb-cursor0` (Debian, Ubuntu). Settings and `app.log` are kept in
`~/.config/CohereTranscribeGUI`. There is no Linux release download; the build script is for Windows only.

Both setup scripts create a `.venv` folder with Python 3.12, PyTorch and the other dependencies.
Cohere Transcribe 2.0 needs a development version of `transformers`, which is pinned to a tested commit.

Run the tests with `.venv\Scripts\python -m unittest discover tests` (Linux: `.venv/bin/python`). None of them needs the model or a GPU.

To build the release yourself, run `.\packaging\build_exe.ps1 -Version 1.0.0`. It writes the app folder and
the release .zip files into `dist\`.

| Folder | What is in it |
| --- | --- |
| `cohere_asr/` | The engine, with no GUI code: audio loading, cutting audio into pieces, the model, repetition-loop recovery, word timing, line breaking, Chinese conversion and subtitle writers. |
| `cohere_gui/` | The PySide6 / QFluentWidgets interface: one module per page, plus settings, translations and background workers. |
| `benchmarks/` | The scripts behind the comparison above. |
| `packaging/` | The PyInstaller build of the Windows release. |
| `tests/` | Unit tests. |

## Credits and license

- This app grew out of [faster-whisper-GUI](https://github.com/CheshireCC/faster-whisper-GUI) by CheshireCC and
  keeps its license, **AGPL-3.0** (see [LICENSE](LICENSE)).
- [Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) is made by Cohere Labs and
  released under the Apache-2.0 license. The model is downloaded from Hugging Face; it is not part of this repository
  or the release.
- The interface uses [PySide6](https://doc.qt.io/qtforpython-6/) and
  [QFluentWidgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets). Silence detection uses
  [Silero VAD](https://github.com/snakers4/silero-vad), and Chinese conversion uses
  [OpenCC](https://github.com/yichen0831/opencc-python).
