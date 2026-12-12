<img src="cohere_gui/assets/app_icon.svg" alt="" width="96" align="right">

# Cohere Transcribe 语音转字幕

[English](README.md) | [繁體中文](README.zh-TW.md) | **简体中文**

一个把音频和视频转成字幕的桌面程序，支持 Windows（Linux 可从源代码运行），使用开放的
[Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) 语音识别模型。
全部在你自己的电脑上运行，不会上传任何文件。

这是独立的社区项目，并非 Cohere 官方制作或背书。

![“结果与导出”页，显示一段英语录音的字幕](docs/images/results-zh_CN.png)

## 下载与运行

1. 打开[最新版本](https://github.com/nbswords/cohere-transcribe-gui/releases/latest)，同一版本的**每一个** .zip 文件都要下载：
   `CohereTranscribeGUI-…-cu128-part1of2.zip` 和 `…-part2of2.zip`（文件名会写共有几个）。程序太大，GitHub 无法放成单个文件，
   所以分成几个普通的 .zip 文件，不需要另外安装软件。
2. 把**每一个** .zip 都解压到**同一个**文件夹，例如 `C:\Apps`：在文件上点右键，选 **全部解压缩…**，
   目标填这个文件夹，每个文件都做一次。每个 .zip 各装同一个 `CohereTranscribeGUI` 文件夹的一部分，合起来才是完整的程序。
3. 打开解压出来的 `CohereTranscribeGUI` 文件夹，双击 **CohereTranscribeGUI.exe**。
   如果 Windows 显示“Windows 已保护你的电脑”，点 **更多信息 > 仍要运行**：这个程序没有数字签名。
4. 添加文件后点 **开始转录**。第一次会从 Hugging Face 下载模型（2B 约 4.3 GB，nano 约 1 GB），所以第一次会比较久。

需要：

- Windows 10 或 11（64 位）。
- NVIDIA 显卡：2B 模型需 8 GB 以上显存（实际约用 6 GB），nano 需 4 GB；驱动程序 570 版以上（CUDA 12.8）。
  没有 NVIDIA 显卡也能用 CPU 运行，但会慢很多倍。
- 安装时约需 13 GB 可用空间：下载文件 3.2 GB、程序 5.3 GB、模型最多 4.3 GB。解压后可删除下载的 .zip 文件，剩约 10 GB。

## 功能

- 批量转录音频与视频文件（mp3、wav、m4a、flac、mp4、mkv、mov 等）。
- 可选 **Cohere Transcribe 2.0**（2B，即 20 亿个参数：较大、最准确）或 **2.0 nano**（0.5B：较小、较快），也可以加载本机的模型文件夹。
- 支持 14 种语言：阿拉伯语、中文、荷兰语、英语、法语、德语、希腊语、意大利语、日语、韩语、波兰语、葡萄牙语、西班牙语、越南语，也能自动检测语言。
- 两种逐字稿风格：**逐字**（保留“嗯、呃”与重复）和 **精简**（去除赘词）。
- 为每个词标上时间，再按句尾、停顿与长度断行，字幕读起来自然。
- 可把中文输出转成繁体中文（台湾用语）或简体中文。
- 导出前可以在表格里直接修改文本和时间。
- 导出 **SRT、VTT、TXT、LRC、ASS、SMI**，编码为 UTF-8；只有在较旧的播放器把中文或日文显示成乱码时，才改选带 BOM 的 UTF-8。
- 界面有英文、繁体中文和简体中文。

不包含说话人标注与翻译，因为模型本身不提供这两项功能。

## 使用方法

![“转录”页](docs/images/transcribe-zh_CN.png)

各页面在窗口左侧的导航栏，点最上方的 **≡** 可以显示页面名称。

1. **转录**（麦克风图标）：添加文件或文件夹，也可以直接拖进窗口。选择语言和逐字稿风格，点 **开始转录**。
   进度条会显示当前步骤和预计剩余时间。
2. **结果与导出**（铅笔图标）：选择文件查看字幕，双击单元格即可修改文本或时间。勾选需要的格式，导出当前文件或全部。
   除非另外指定输出文件夹，字幕会保存在源文件旁边。
3. **模型**（机器人图标）：选择模型、计算设备（GPU 或 CPU）和精度，加载或卸载。点 **开始转录** 时如果还没加载，会自动加载选定的模型。
4. **设置**（左下角齿轮图标）：界面语言、浅色或深色外观，以及模型下载位置。界面语言要重新启动程序后才会生效。

设置按用户分别保存在 `%LOCALAPPDATA%\CohereTranscribeGUI\settings.json`，日志文件 `app.log` 也在同一个文件夹。
除非另外指定，模型会放在 Hugging Face 的标准缓存（`%USERPROFILE%\.cache\huggingface\hub`）。

## 使用建议

- 知道语言时请**直接选择语言**。自动检测可以用，但指定语言的结果更稳定。
- **跳过静音** 默认关闭。开启后，静音很多的长录音可以省时间，但静音检测可能会漏掉小声或耳语的语音；
  漏掉小声语音时，可以调低检测阈值。
- 遇到很长的笑声、歌声或拉长的声音时，模型有时会卡住、一直重复同一个音。程序会检测到并把那一段切成两半重新转录，
  再把残留的重复删掉。这类录音会花比较久的时间。
- 显存较小，或速度比极致准确度更重要时，可以改用 **nano**。
- **精度** 请保持 bfloat16。float16 是给不支持 bfloat16 的较旧显卡用的（GTX 10、16 系列与 RTX 20 系列）；在我们的测试中它并没有更准。

## 常见问题

| 问题 | 解决方法 |
| --- | --- |
| 模型下载失败或很慢 | 确认网络连接后再点一次 **开始转录**，下载会续传。无法访问 Hugging Face 的地区，可改用镜像站：在“命令提示符”运行一次 `setx HF_ENDPOINT https://hf-mirror.com`，再启动程序。 |
| 出现“CUDA out of memory” | 关掉其他使用显卡的程序，或在 **模型** 页改用 nano。 |
| 程序只用 CPU | 把 NVIDIA 驱动程序更新到 570 版以上。找不到可用的 GPU 时，**模型** 页会显示提示。 |
| 进度条停住一段时间 | 通常是一段笑声或重复的声音正在重新转录，会自己继续。 |
| 其他问题 | 查看 `%LOCALAPPDATA%\CohereTranscribeGUI\app.log`。反馈问题时请附上这个文件，但先删掉里面列出的文件名与文件夹名称。 |

## 与 Whisper 的比较

以 FLEURS（一套公开的朗读句子录音）的五种语言、一张 RTX 4070 Ti 实测。英语和西班牙语是词错误率，中日韩是字错误率，越低越好。
测试方法、所有配置与测试的局限见 [benchmarks/](benchmarks/README.md)（英文）。

| | 错误率，10–14 分钟长文件（英 / 西 / 中 / 日 / 韩） | 长文件速度 | 300 个短文件 |
| --- | --- | --- | --- |
| Whisper large-v3（faster-whisper） | 19.5% / 20.0% / 44.9% / 36.1% / 33.8% | 实时的 7 倍 | 230 秒 |
| Whisper large-v3-turbo | 12.2% / 4.3% / 10.6% / 13.6% / 17.7% | 48 倍 | 86 秒 |
| **Cohere Transcribe 2.0（本程序）** | **6.4% / 3.5% / 7.5% / 4.4% / 3.4%** | **87 倍** | **56 秒** |
| Cohere Transcribe 2.0 nano | 7.1% / 4.1% / 9.4% / 6.4% / 3.7% | 152 倍 | |

短文件的差距比较小（Cohere 2.0：5.5% / 2.7% / 7.6% / 3.3% / 3.2%；Whisper large-v3：7.4% / 4.4% / 7.9% / 4.9% / 4.3%）。
长文件中 Whisper 会整句漏掉或重复。

FLEURS 是干净的朗读语音；有噪音、音乐或日常对话的录音，模型之间的排名可能不同。

## 从源代码运行

需要 [uv](https://docs.astral.sh/uv/)（`winget install astral-sh.uv`）和 git。

```powershell
git clone https://github.com/nbswords/cohere-transcribe-gui.git
cd cohere-transcribe-gui
.\setup_env.ps1                  # NVIDIA 驱动程序 570 版以上
# .\setup_env.ps1 -Torch cu126   # NVIDIA 驱动程序较旧
# .\setup_env.ps1 -Torch cpu     # 没有 NVIDIA 显卡
.\run_gui.ps1
```

**Linux** 改用 shell 脚本（安装 uv：`curl -LsSf https://astral.sh/uv/install.sh | sh`）：

```bash
git clone https://github.com/nbswords/cohere-transcribe-gui.git
cd cohere-transcribe-gui
./setup_env.sh                    # NVIDIA 驱动程序 570 版以上
# ./setup_env.sh --torch cu126    # NVIDIA 驱动程序较旧
# ./setup_env.sh --torch cpu      # 没有 NVIDIA 显卡
./run_gui.sh
```

如果在 X11 桌面打不开窗口，错误信息提到 "xcb"，请安装 Qt 需要的系统包：`sudo apt install libxcb-cursor0`
（Debian、Ubuntu）。设置和 `app.log` 保存在 `~/.config/CohereTranscribeGUI`。Linux 没有提供下载版；构建脚本只支持 Windows。

两个安装脚本都会创建 `.venv` 文件夹，包含 Python 3.12、PyTorch 和其他依赖。
Cohere Transcribe 2.0 需要开发中版本的 `transformers`，已固定在测试过的版本。

运行测试：`.venv\Scripts\python -m unittest discover tests`（Linux：`.venv/bin/python`），都不需要模型或 GPU。

自己构建发布版：运行 `.\packaging\build_exe.ps1 -Version 1.0.0`，程序文件夹和发布用的 .zip 文件会输出到 `dist\`。

| 文件夹 | 内容 |
| --- | --- |
| `cohere_asr/` | 识别引擎（不含界面代码）：读取音频、切段、模型、重复循环恢复、逐字时间、断行、繁简转换、字幕输出。 |
| `cohere_gui/` | PySide6 / QFluentWidgets 界面：每个页面一个模块，另有设置、翻译与后台线程。 |
| `benchmarks/` | 上方比较所用的脚本。 |
| `packaging/` | Windows 发布版的 PyInstaller 构建。 |
| `tests/` | 单元测试。 |

## 致谢与许可

- 本程序源自 CheshireCC 的 [faster-whisper-GUI](https://github.com/CheshireCC/faster-whisper-GUI)，沿用其许可证：**AGPL-3.0**（见 [LICENSE](LICENSE)）。
- [Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) 由 Cohere Labs 制作，以 Apache-2.0 许可证发布。
  模型从 Hugging Face 下载，不包含在本项目或发布版中。
- 界面使用 [PySide6](https://doc.qt.io/qtforpython-6/) 与 [QFluentWidgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets)；
  静音检测使用 [Silero VAD](https://github.com/snakers4/silero-vad)，繁简转换使用 [OpenCC](https://github.com/yichen0831/opencc-python)。
