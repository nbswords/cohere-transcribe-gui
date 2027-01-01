<p align="center"><img src="cohere_gui/assets/app_icon.svg" alt="" width="96"></p>

<h1 align="center">Cohere Transcribe 语音转字幕</h1>

<p align="center">
把音频和视频转成字幕。全部在你自己的电脑上运行，不会上传任何文件。<br>
<a href="README.md">English</a> | <a href="README.zh-TW.md">繁體中文</a> | <b>简体中文</b>
</p>

![结果与导出页](docs/images/results-zh_CN.png)

使用 [Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) 语音识别模型。
这是独立的社区项目，并非 Cohere 官方制作。
工作原理和与 Whisper 的比较：[Medium 介绍文章（英文）](https://medium.com/@nbswords/cohere-transcribe-2-0-gui-a-free-desktop-app-that-turns-audio-into-subtitles-597dce810bdb)。

## 下载与安装（Windows）

1. 到[最新版本](https://github.com/nbswords/cohere-transcribe-gui/releases/latest)下载**两个** .zip 文件：`….part1.zip` 和 `….part2.zip`。
2. 两个文件都**解压到同一个文件夹**：在文件上点右键 →“全部解压缩”→ 两次都选同一个目标位置。
3. 打开 `CohereTranscribeGUI` 文件夹，双击 **CohereTranscribeGUI.exe**。
   如果出现“Windows 已保护你的电脑”，点“更多信息”→“仍要运行”。
4. 添加文件，点 **开始转录**。第一次会自动下载模型（约 4.3 GB），请稍候。

> 为什么是两个文件？程序约 5 GB，而 GitHub 每个文件最大 2 GB。

| 需要 | |
| --- | --- |
| 系统 | Windows 10 或 11（64 位）。Linux 或 macOS 请看[从源代码运行](#从源代码运行) |
| 显卡 | NVIDIA，显存 8 GB 以上（nano 模型 4 GB），驱动程序 570 版以上；或 Apple 芯片的 Mac（[从源代码运行](#从源代码运行)）。没有也能用 CPU，但慢很多 |
| 硬盘空间 | 约 13 GB。装好后可删除 .zip 文件，剩约 10 GB |

## 功能

- 一次转录多个音频或视频文件（mp3、wav、m4a、flac、mp4、mkv、mov 等）
- 14 种语言，也能自动检测：中文、英语、日语、韩语、西班牙语、法语、德语、意大利语、葡萄牙语、荷兰语、波兰语、希腊语、阿拉伯语、越南语
- 导出 SRT、VTT、TXT、LRC、ASS、SMI
- 卡拉 OK：ASS 逐字变色（PotPlayer、mpv、VLC），LRC 每个字标上时间（foobar2000 等音乐播放器）
- 在自己的电脑上翻译字幕，可以用 [Ollama](https://ollama.com) 里的任何模型；导出时可以只放译文，或原文下面加一行译文
- 可以打开现有的 SRT、VTT、ASS、LRC 字幕来修改或翻译，导出时除非你同意，不会覆盖打开的文件
- 导出前可以直接修改字幕的文字和时间
- 中文可转成繁体（台湾用语）或简体
- 界面语言：English、繁體中文、简体中文

不支持说话人标记（模型本身没有这项功能）。

## 使用方法

![转录页](docs/images/transcribe-zh_CN.png)

1. **转录**：添加文件（也可以直接拖进窗口），选择语言，点 **开始转录**。
2. **结果与导出**：检查字幕，双击可以修改。勾选格式后导出。点击 **导出当前文件** 可以自己命名，方便保留多个版本；点击 **导出全部** 会沿用原文件名，保存在原文件旁边。
3. **模型**（不一定要用）：改用更快的 nano 模型，或改用 CPU。
4. **设置**（左下角齿轮）：界面语言、浅色或深色外观。

小技巧：

- **知道语言就直接选**，结果比自动检测稳定。
- 显存不够，或想要更快，改用 **nano** 模型。
- 旧播放器把中文或日文显示成乱码时，导出编码改选“UTF-8（含 BOM，旧版播放器）”。
- 小声或耳语很多的录音，请保持“跳过静音”关闭（默认就是关闭）。
- **歌曲与卡拉 OK**：“内容”选“歌曲”，拉长音就不会被切成两行；导出 ASS 或 LRC 前打开“逐字时间（卡拉 OK）”。歌声的错字比说话多，导出前请先检查文字。

## 翻译字幕（可选）

翻译用 [Ollama](https://ollama.com) 在你的电脑上运行。Ollama 是免费的语言模型运行程序，不会把内容传到网上。

1. 从 [ollama.com](https://ollama.com) 安装 Ollama，装好后会自动启动。
2. 下载模型：打开“命令提示符”，运行 `ollama pull gemma4:e4b`（下载 9.6 GB，运行时约占 3.3 GB 显存）。
3. 在 **结果与导出** 选“翻译成”和“翻译模型”，按 **翻译此文件** 或 **翻译全部**。译文会出现在新的一栏，可以直接修改。
4. 在“字幕内容”选 **原文**、**译文** 或 **原文＋译文（两行）**，再导出。

要翻译已有的字幕，在 **结果与导出** 点击 **打开字幕文件…**（或把 SRT、VTT、ASS、LRC 文件拖进窗口），再按第 3、4 步操作。导出会存成新文件，例如 `movie (2).srt`，打开的原文件不会被改动。

Ollama 里装的任何模型都能选。推荐 Gemma 4 E4B，是因为在测试过的小模型中，它在每种目标语言都翻得最好（12 组语言中的 11 组）（[测试方式](benchmarks/translation.md)，英文）。小模型还是会出错，尤其是人名，分享前请先检查译文。

## 常见问题

| 问题 | 解决方法 |
| --- | --- |
| 模型下载失败或很慢 | 再点一次 **开始转录**，下载会继续。连不上 Hugging Face 时，在“命令提示符”运行一次 `setx HF_ENDPOINT https://hf-mirror.com`，再重新打开程序。 |
| 出现“CUDA out of memory” | 关闭其他使用显卡的程序，或在 **模型** 页改用 nano。 |
| 只用 CPU、速度很慢 | 把 NVIDIA 驱动程序更新到 570 版以上。 |
| 进度条停住一阵子 | 通常是笑声或拖长的声音正在重新转录，稍等就会继续。 |
| 翻译模型列表是空的 | 启动 Ollama（在开始菜单里），再按 **刷新**。 |
| 其他问题 | 日志在 `%LOCALAPPDATA%\CohereTranscribeGUI\app.log`（macOS：`~/Library/Preferences/CohereTranscribeGUI/app.log`）。反馈问题时可以附上，但请先删掉里面的文件名。 |

## 准确度：与 Whisper 比较

用公开的 FLEURS 朗读录音（每种语言一个 10–14 分钟的长文件）在 RTX 4070 Ti 上测试。错误率是识别结果和人工逐字稿相比，错、漏、多出来的词或字占多少比例：英文、西班牙文用词错误率（WER），中日韩因为词之间没有空格，用字错误率（CER）。越低越好；🥇 表示该栏最佳。

| 模型 | 错误率（英 / 西 / 中 / 日 / 韩） | 速度（实时的几倍） |
| --- | --- | --- |
| Whisper large-v3 | 19.5% / 20.0% / 44.9% / 36.1% / 33.8% | 7 倍 |
| Whisper large-v3-turbo | 12.2% / 4.3% / 10.6% / 13.6% / 17.7% | 48 倍 |
| **Cohere Transcribe 2.0（本程序默认）** | 🥇 **6.4% / 3.5% / 7.5% / 4.4% / 3.4%** | 87 倍 |
| Cohere Transcribe 2.0 nano | 7.1% / 4.1% / 9.4% / 6.4% / 3.7% | 🥇 152 倍 |

Whisper 是用 [faster-whisper](https://github.com/SYSTRAN/faster-whisper) 1.1.1（多数 Whisper 程序使用的库）的默认设置运行。
开启跳过静音、或用调校过的 faster-whisper-GUI 设置时，Whisper 在部分语言更好，但英语会差很多（68%）；所有长文件仍是 Cohere 最准。

速度是和录音本身的长度相比：87 倍代表 10 分钟的录音约 7 秒转完。

朗读录音很干净；有噪音、音乐或日常对话时，结果可能不同。测试方法、所有设置和完整数据见 [benchmarks/](benchmarks/README.md)（英文）。

## 从源代码运行

需要 git 和 [uv](https://docs.astral.sh/uv/)。

**Windows**（PowerShell；安装 uv：`winget install astral-sh.uv`）：

```powershell
git clone https://github.com/nbswords/cohere-transcribe-gui.git
cd cohere-transcribe-gui
.\setup_env.ps1
.\run_gui.ps1
```

**Linux 或 macOS**（安装 uv：`curl -LsSf https://astral.sh/uv/install.sh | sh`）：

```bash
git clone https://github.com/nbswords/cohere-transcribe-gui.git
cd cohere-transcribe-gui
./setup_env.sh
./run_gui.sh
```

NVIDIA 驱动程序较旧时，安装改用 `-Torch cu126`（Linux：`--torch cu126`）；没有 NVIDIA 显卡用 `cpu`。
Linux 上窗口打不开、错误信息提到 "xcb" 时，运行 `sudo apt install libxcb-cursor0`。
macOS 需要 Apple 芯片的 Mac（M1 以上）和 macOS 14 以上，会使用它的 GPU（MPS）。这是新功能，还没在真正的 Mac 上测试过，有问题请反馈。内存 8 GB 的 Mac 请在 **模型** 页选 nano。没有现成的 Mac 应用。

<details>
<summary>给开发者</summary>

- 测试：`.venv\Scripts\python -m unittest discover tests`（Linux 和 macOS：`.venv/bin/python`），不需要模型或 GPU。
- 构建 Windows 发布版：`.\packaging\build_exe.ps1 -Version 1.0.0`，输出到 `dist\v1.0.0\`。
- 设置文件：Windows 在 `%LOCALAPPDATA%\CohereTranscribeGUI`，Linux 在 `~/.config/CohereTranscribeGUI`，macOS 在 `~/Library/Preferences/CohereTranscribeGUI`。
- 模型放在 Hugging Face 的标准缓存，可在设置页改位置。
- `transformers` 固定在一个测试过的开发版 commit，因为 Cohere Transcribe 2.0 还没进正式版。

| 文件夹 | 内容 |
| --- | --- |
| `cohere_asr/` | 识别引擎（不含界面）：读取音频、切段、模型、重复循环处理、逐字时间、切行、繁简转换、字幕输出 |
| `cohere_gui/` | PySide6 / QFluentWidgets 界面 |
| `benchmarks/` | 准确度比较的脚本 |
| `packaging/` | Windows 发布版的构建 |
| `tests/` | 单元测试 |

</details>

## 许可与致谢

- 本程序源自 CheshireCC 的 [faster-whisper-GUI](https://github.com/CheshireCC/faster-whisper-GUI)，许可为 **AGPL-3.0**（见 [LICENSE](LICENSE)）。
- [Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) 由 Cohere Labs 制作（Apache-2.0），从 Hugging Face 下载，不包含在本项目中。
- 使用 [PySide6](https://doc.qt.io/qtforpython-6/)、[QFluentWidgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets)、[Silero VAD](https://github.com/snakers4/silero-vad)、[OpenCC](https://github.com/yichen0831/opencc-python)。翻译使用 [Ollama](https://ollama.com) 和你在其中安装的模型，各有自己的许可证。
