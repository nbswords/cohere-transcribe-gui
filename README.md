<p align="center"><img src="cohere_gui/assets/app_icon.svg" alt="" width="96"></p>

<h1 align="center">Cohere Transcribe GUI</h1>

<p align="center">
Turn audio and video into subtitles. Everything runs on your own computer; nothing is uploaded.<br>
<b>English</b> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.zh-CN.md">简体中文</a>
</p>

![The Results & export page](docs/images/results-en.png)

Uses the [Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) speech recognition model.
This is an independent community project, not made by Cohere.
How it works and how it compares with Whisper: [blog post on Medium](https://medium.com/@nbswords/cohere-transcribe-2-0-gui-a-free-desktop-app-that-turns-audio-into-subtitles-597dce810bdb).

## Download and install (Windows)

1. From the [latest release](https://github.com/nbswords/cohere-transcribe-gui/releases/latest), download **both** .zip files: `….part1.zip` and `….part2.zip`.
2. Extract **both into the same folder**: right-click a file → **Extract All…** → choose the same destination both times.
3. Open the `CohereTranscribeGUI` folder and double-click **CohereTranscribeGUI.exe**.
   If Windows says "Windows protected your PC", click **More info** → **Run anyway**.
4. Add files and press **Start**. The first time, the app downloads the model (about 4.3 GB), so give it a moment.

> Why two files? The app is about 5 GB, and GitHub allows at most 2 GB per file.

| You need | |
| --- | --- |
| System | Windows 10 or 11, 64-bit. For Linux or macOS, see [Run from source](#run-from-source) |
| Graphics card | NVIDIA with 8 GB of memory or more (4 GB for the nano model), driver 570 or later; or an Apple silicon Mac, [from source](#run-from-source). Without one it runs on the CPU, much slower |
| Disk space | About 13 GB. Delete the .zip files after installing to get back to about 10 GB |

## Features

- Transcribes many audio or video files at once (mp3, wav, m4a, flac, mp4, mkv, mov, …)
- 14 languages, or detects the language for you: Arabic, Chinese, Dutch, English, French, German, Greek, Italian, Japanese, Korean, Polish, Portuguese, Spanish, Vietnamese
- Exports SRT, VTT, TXT, LRC, ASS and SMI
- Karaoke: ASS that colours each word as it is sung (PotPlayer, mpv, VLC) and LRC with a time on every word (foobar2000 and other music players)
- Translates subtitles on your own computer with any model in [Ollama](https://ollama.com), and exports the translation alone or under the original line
- Opens existing SRT, VTT, ASS and LRC subtitles to edit or translate them; exports never overwrite the opened file unless you say so
- Lets you fix subtitle text and times before exporting
- Can convert Chinese to Traditional (Taiwan wording) or Simplified
- Interface in English, 繁體中文 and 简体中文

It does not label speakers (the model cannot).

## How to use it

![The Transcribe page](docs/images/transcribe-en.png)

1. **Transcribe**: add files (or drag them onto the window), pick the language, press **Start**.
2. **Results & export**: check the subtitles and double-click to fix them. Tick the formats and export. **Export this file** lets you choose the name, so you can keep several versions; **Export all** names each file after its original and saves it next to it.
3. **Model** (optional): switch to the faster nano model, or to the CPU.
4. **Settings** (gear, bottom left): interface language and light or dark theme.

Tips:

- **Pick the language when you know it.** Results are steadier than with automatic detection.
- Use the **nano** model on smaller graphics cards or when speed matters most.
- If an older player shows Chinese or Japanese as garbled text, export with "UTF-8 with BOM (older players)".
- For recordings with a lot of quiet or whispered speech, keep **Skip silence** off (it is off by default).
- **Songs and karaoke**: set **Content** to **Songs** so held notes do not split lines, then turn on **Word timing (karaoke)** before exporting ASS or LRC. Sung lyrics have more mistakes than speech, so check the text first.

## Translating subtitles (optional)

Translation runs on your computer with [Ollama](https://ollama.com), a free program that runs language models. Nothing is sent online.

1. Install Ollama from [ollama.com](https://ollama.com); it starts by itself.
2. Get a model: open a Command Prompt and run `ollama pull gemma4:e4b` (a 9.6 GB download; it uses about 3.3 GB of graphics memory).
3. On **Results & export**, pick **Translate into** and the **Translation model**, then press **Translate this file** or **Translate all**. The translations appear in a new column, where you can fix them.
4. Under **Subtitle text**, choose **Original**, **Translation** or **Original + translation (two lines)**, then export.

To translate subtitles you already have, press **Open subtitles…** on **Results & export** (or drag SRT, VTT, ASS or LRC files onto the window), then follow steps 3 and 4. The export is saved as a new file, such as `movie (2).srt`, so the opened file is kept as it was.

Any model Ollama has installed can be chosen. Gemma 4 E4B is recommended because it translated best of the small models tested, for every target language measured (11 of 12 language pairs) ([how it was measured](benchmarks/translation.md)). Small models still make mistakes, especially with names, so check the translation before you share it.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| The model download fails or is slow | Press **Start** again; the download resumes. If Hugging Face is blocked where you are, run `setx HF_ENDPOINT https://hf-mirror.com` once in a Command Prompt, then reopen the app. |
| "CUDA out of memory" | Close other programs that use the graphics card, or switch to nano on the **Model** page. |
| It only uses the CPU and is slow | Update the NVIDIA driver to version 570 or later. |
| The progress bar stops for a while | Usually laughter or a drawn-out sound being transcribed again; it continues on its own. |
| The translation model list is empty | Start Ollama (it is in the Start menu), then press **Refresh**. |
| Something else | The log is at `%LOCALAPPDATA%\CohereTranscribeGUI\app.log` (macOS: `~/Library/Preferences/CohereTranscribeGUI/app.log`). You can attach it to an issue; remove your file names from it first. |

## Accuracy compared with Whisper

Tested on public FLEURS read-speech recordings (one 10–14 minute file per language) on an RTX 4070 Ti. Error rate is the share of words the model got wrong, missed or added, compared with a human transcript: word error rate (WER) for English and Spanish, character error rate (CER) for Chinese, Japanese and Korean, which do not put spaces between words. Lower is better; 🥇 marks the best in each column.

| Model | Error rate (en / es / zh / ja / ko) | Speed (× real time) |
| --- | --- | --- |
| Whisper large-v3 | 19.5% / 20.0% / 44.9% / 36.1% / 33.8% | 7× |
| Whisper large-v3-turbo | 12.2% / 4.3% / 10.6% / 13.6% / 17.7% | 48× |
| **Cohere Transcribe 2.0 (this app's default)** | 🥇 **6.4% / 3.5% / 7.5% / 4.4% / 3.4%** | 87× |
| Cohere Transcribe 2.0 nano | 7.1% / 4.1% / 9.4% / 6.4% / 3.7% | 🥇 152× |

Whisper was run with [faster-whisper](https://github.com/SYSTRAN/faster-whisper) 1.1.1, the library most Whisper apps use, at its default settings.
With silence skipping or tuned faster-whisper-GUI settings Whisper did better on some languages but much worse on English (68%); Cohere stayed ahead on every long file.

Speed is compared with the audio's own length: 87× means a 10-minute recording takes about 7 seconds.

Read speech is clean; noise, music or casual conversation can change the results. See [benchmarks/](benchmarks/README.md) for the method, every setup and all numbers.

## Run from source

You need git and [uv](https://docs.astral.sh/uv/).

**Windows** (PowerShell; install uv with `winget install astral-sh.uv`):

```powershell
git clone https://github.com/nbswords/cohere-transcribe-gui.git
cd cohere-transcribe-gui
.\setup_env.ps1
.\run_gui.ps1
```

**Linux or macOS** (install uv with `curl -LsSf https://astral.sh/uv/install.sh | sh`):

```bash
git clone https://github.com/nbswords/cohere-transcribe-gui.git
cd cohere-transcribe-gui
./setup_env.sh
./run_gui.sh
```

With an older NVIDIA driver, set up with `-Torch cu126` (Linux: `--torch cu126`); without an NVIDIA card, use `cpu`.
If the window does not open on Linux and the error mentions "xcb", run `sudo apt install libxcb-cursor0`.
macOS needs an Apple silicon Mac (M1 or later) with macOS 14 or later, and uses its GPU (MPS). This is new and not yet tested on a real Mac, so please report problems. On a Mac with 8 GB of memory, choose nano on the **Model** page. There is no ready-to-run Mac app.

<details>
<summary>For developers</summary>

- Tests: `.venv\Scripts\python -m unittest discover tests` (Linux and macOS: `.venv/bin/python`). None needs the model or a GPU.
- Build the Windows release: `.\packaging\build_exe.ps1 -Version 1.0.0`; it writes to `dist\v1.0.0\`.
- Settings live in `%LOCALAPPDATA%\CohereTranscribeGUI` on Windows, `~/.config/CohereTranscribeGUI` on Linux, and `~/Library/Preferences/CohereTranscribeGUI` on macOS.
- Models go in the standard Hugging Face cache; the Settings page can change the folder.
- `transformers` is pinned to a tested development commit, because Cohere Transcribe 2.0 is not in a release yet.

| Folder | What is in it |
| --- | --- |
| `cohere_asr/` | The engine, with no GUI code: audio loading, cutting into pieces, the model, repetition-loop recovery, word timing, line breaking, Chinese conversion, subtitle writers |
| `cohere_gui/` | The PySide6 / QFluentWidgets interface |
| `benchmarks/` | The scripts behind the accuracy comparison |
| `packaging/` | The Windows release build |
| `tests/` | Unit tests |

</details>

## License and credits

- This app grew out of [faster-whisper-GUI](https://github.com/CheshireCC/faster-whisper-GUI) by CheshireCC and keeps its license, **AGPL-3.0** (see [LICENSE](LICENSE)).
- [Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) is made by Cohere Labs (Apache-2.0). It is downloaded from Hugging Face and is not part of this project.
- Built with [PySide6](https://doc.qt.io/qtforpython-6/), [QFluentWidgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets), [Silero VAD](https://github.com/snakers4/silero-vad) and [OpenCC](https://github.com/yichen0831/opencc-python). Translation uses [Ollama](https://ollama.com) and the models you install in it, which have their own licenses.
