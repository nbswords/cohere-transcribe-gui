<p align="center"><img src="cohere_gui/assets/app_icon.svg" alt="" width="96"></p>

<h1 align="center">Cohere Transcribe 語音轉字幕</h1>

<p align="center">
把音訊和影片轉成字幕。全部在你自己的電腦上執行，不會上傳任何檔案。<br>
<a href="README.md">English</a> | <b>繁體中文</b> | <a href="README.zh-CN.md">简体中文</a>
</p>

![結果與匯出頁](docs/images/results-zh_TW.png)

使用 [Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) 語音辨識模型。
這是獨立的社群專案，並非 Cohere 官方製作。
運作原理和與 Whisper 的比較：[Medium 介紹文章（英文）](https://medium.com/@nbswords/cohere-transcribe-2-0-gui-a-free-desktop-app-that-turns-audio-into-subtitles-597dce810bdb)。

## 下載與安裝（Windows）

1. 到[最新版本](https://github.com/nbswords/cohere-transcribe-gui/releases/latest)下載**兩個** .zip 檔：`….part1.zip` 和 `….part2.zip`。
2. 兩個檔都**解壓縮到同一個資料夾**：在檔案上按右鍵 →「全部解壓縮」→ 兩次都選同一個目的地。
3. 打開 `CohereTranscribeGUI` 資料夾，雙擊 **CohereTranscribeGUI.exe**。
   如果出現「Windows 已保護您的電腦」，按「其他資訊」→「仍要執行」。
4. 加入檔案，按 **開始轉錄**。第一次會自動下載模型（約 4.3 GB），請稍候。

> 為什麼是兩個檔？程式約 5 GB，而 GitHub 每個檔案最大 2 GB。

| 需要 | |
| --- | --- |
| 系統 | Windows 10 或 11（64 位元）。Linux 或 macOS 請看[從原始碼執行](#從原始碼執行) |
| 顯示卡 | NVIDIA，顯示記憶體 8 GB 以上（nano 模型 4 GB），驅動程式 570 版以上；或 Apple 晶片的 Mac（[從原始碼執行](#從原始碼執行)）。沒有也能用 CPU，但慢很多 |
| 硬碟空間 | 約 13 GB。裝好後可刪掉 .zip 檔，剩約 10 GB |

## 功能

- 一次轉錄多個音訊或影片檔（mp3、wav、m4a、flac、mp4、mkv、mov 等）
- 14 種語言，也能自動偵測：中文、英文、日文、韓文、西班牙文、法文、德文、義大利文、葡萄牙文、荷蘭文、波蘭文、希臘文、阿拉伯文、越南文
- 匯出 SRT、VTT、TXT、LRC、ASS、SMI
- 卡拉 OK：ASS 逐字變色（PotPlayer、mpv、VLC），LRC 每個字標上時間（foobar2000 等音樂播放器）
- 在自己的電腦上翻譯字幕，可以用 [Ollama](https://ollama.com) 裡的任何模型；匯出時可以只放譯文，或原文下面加一行譯文
- 可以開啟現有的 SRT、VTT、ASS、LRC 字幕來修改或翻譯，匯出時除非你同意，不會覆蓋開啟的檔案
- 匯出前可以直接修改字幕的文字和時間
- 中文可轉成繁體（台灣用語）或簡體
- 介面語言：English、繁體中文、简体中文

不支援說話者標記（模型本身沒有這項功能）。

## 使用方式

![轉錄頁](docs/images/transcribe-zh_TW.png)

1. **轉錄**：加入檔案（也可以直接拖進視窗），選擇語言，按 **開始轉錄**。
2. **結果與匯出**：檢查字幕，雙擊可以修改。勾選格式後匯出。按 **匯出目前檔案** 可以自己命名，方便保留多個版本；按 **匯出全部** 會沿用原始檔名，存在原始檔案旁邊。
3. **模型**（不一定要用）：改用較快的 nano 模型，或改用 CPU。
4. **設定**（左下角齒輪）：介面語言、淺色或深色外觀。

小技巧：

- **知道語言就直接選**，結果比自動偵測穩定。
- 顯示記憶體不夠，或想要更快，改用 **nano** 模型。
- 舊播放器把中文或日文顯示成亂碼時，匯出編碼改選「UTF-8（含 BOM，舊版播放器）」。
- 小聲或耳語很多的錄音，請保持「略過靜音」關閉（預設就是關閉）。
- **歌曲與卡拉 OK**：「內容」選「歌曲」，拉長音就不會被切成兩行；匯出 ASS 或 LRC 前打開「逐字時間（卡拉 OK）」。歌聲的錯字比說話多，匯出前請先檢查文字。

## 翻譯字幕（選用）

翻譯用 [Ollama](https://ollama.com) 在你的電腦上執行。Ollama 是免費的語言模型執行程式，不會把內容傳到網路上。

1. 從 [ollama.com](https://ollama.com) 安裝 Ollama，裝好後會自動啟動。
2. 下載模型：打開「命令提示字元」，執行 `ollama pull gemma4:e4b`（下載 9.6 GB，執行時約佔 3.3 GB 顯示記憶體）。
3. 在 **結果與匯出** 選「翻譯成」和「翻譯模型」，按 **翻譯此檔案** 或 **翻譯全部**。譯文會出現在新的一欄，可以直接修改。
4. 在「字幕內容」選 **原文**、**譯文** 或 **原文＋譯文（兩行）**，再匯出。

要翻譯手上已有的字幕，在 **結果與匯出** 按 **開啟字幕檔…**（或把 SRT、VTT、ASS、LRC 檔拖進視窗），再照第 3、4 步做。匯出會存成新檔，例如 `movie (2).srt`，開啟的原檔不會被改動。

Ollama 裡裝的任何模型都能選。推薦 Gemma 4 E4B，是因為在測試過的小模型中，它在每種目標語言都翻得最好（12 組語言中的 11 組）（[測試方式](benchmarks/translation.md)，英文）。小模型還是會出錯，尤其是人名，分享前請先檢查譯文。

## 常見問題

| 問題 | 解決方式 |
| --- | --- |
| 模型下載失敗或很慢 | 再按一次 **開始轉錄**，下載會接續。連不上 Hugging Face 時，在「命令提示字元」執行一次 `setx HF_ENDPOINT https://hf-mirror.com`，再重新開啟程式。 |
| 出現「CUDA out of memory」 | 關掉其他使用顯示卡的程式，或在 **模型** 頁改用 nano。 |
| 只用 CPU、速度很慢 | 把 NVIDIA 驅動程式更新到 570 版以上。 |
| 進度列停住一陣子 | 通常是笑聲或拉長的聲音正在重新轉錄，等一下就會繼續。 |
| 翻譯模型清單是空的 | 啟動 Ollama（在開始選單裡），再按 **重新整理**。 |
| 其他問題 | 記錄檔在 `%LOCALAPPDATA%\CohereTranscribeGUI\app.log`（macOS：`~/Library/Preferences/CohereTranscribeGUI/app.log`）。回報問題時可以附上，但請先刪掉裡面的檔名。 |

## 準確度：與 Whisper 比較

用公開的 FLEURS 朗讀錄音（每種語言一個 10–14 分鐘的長檔）在 RTX 4070 Ti 上測試。錯誤率是辨識結果和人工逐字稿相比，錯、漏、多出來的詞或字佔多少比例：英文、西班牙文用詞錯誤率（WER），中日韓因為詞之間沒有空格，用字錯誤率（CER）。越低越好；🥇 表示該欄最佳。

| 模型 | 錯誤率（英 / 西 / 中 / 日 / 韓） | 速度（即時的幾倍） |
| --- | --- | --- |
| Whisper large-v3 | 19.5% / 20.0% / 44.9% / 36.1% / 33.8% | 7 倍 |
| Whisper large-v3-turbo | 12.2% / 4.3% / 10.6% / 13.6% / 17.7% | 48 倍 |
| **Cohere Transcribe 2.0（本程式預設）** | 🥇 **6.4% / 3.5% / 7.5% / 4.4% / 3.4%** | 87 倍 |
| Cohere Transcribe 2.0 nano | 7.1% / 4.1% / 9.4% / 6.4% / 3.7% | 🥇 152 倍 |

Whisper 是用 [faster-whisper](https://github.com/SYSTRAN/faster-whisper) 1.1.1（多數 Whisper 程式使用的函式庫）的預設設定執行。
開啟略過靜音、或用調校過的 faster-whisper-GUI 設定時，Whisper 在部分語言較好，但英文會差很多（68%）；所有長檔仍是 Cohere 最準。

速度是和錄音本身的長度相比：87 倍代表 10 分鐘的錄音約 7 秒轉完。

朗讀錄音很乾淨；有雜音、音樂或日常對話時，結果可能不同。測試方法、所有設定和完整數據見 [benchmarks/](benchmarks/README.md)（英文）。

## 從原始碼執行

需要 git 和 [uv](https://docs.astral.sh/uv/)。

**Windows**（PowerShell；安裝 uv：`winget install astral-sh.uv`）：

```powershell
git clone https://github.com/nbswords/cohere-transcribe-gui.git
cd cohere-transcribe-gui
.\setup_env.ps1
.\run_gui.ps1
```

**Linux 或 macOS**（安裝 uv：`curl -LsSf https://astral.sh/uv/install.sh | sh`）：

```bash
git clone https://github.com/nbswords/cohere-transcribe-gui.git
cd cohere-transcribe-gui
./setup_env.sh
./run_gui.sh
```

NVIDIA 驅動程式較舊時，安裝改用 `-Torch cu126`（Linux：`--torch cu126`）；沒有 NVIDIA 顯示卡用 `cpu`。
Linux 上視窗打不開、錯誤訊息提到 "xcb" 時，執行 `sudo apt install libxcb-cursor0`。
macOS 需要 Apple 晶片的 Mac（M1 以上）和 macOS 14 以上，會使用它的 GPU（MPS）。這是新功能，還沒在真正的 Mac 上測試過，有問題請回報。記憶體 8 GB 的 Mac 請在 **模型** 頁選 nano。沒有現成的 Mac 應用程式。

<details>
<summary>給開發者</summary>

- 測試：`.venv\Scripts\python -m unittest discover tests`（Linux 和 macOS：`.venv/bin/python`），不需要模型或 GPU。
- 建置 Windows 發行版：`.\packaging\build_exe.ps1 -Version 1.0.0`，輸出到 `dist\v1.0.0\`。
- 設定檔：Windows 在 `%LOCALAPPDATA%\CohereTranscribeGUI`，Linux 在 `~/.config/CohereTranscribeGUI`，macOS 在 `~/Library/Preferences/CohereTranscribeGUI`。
- 模型放在 Hugging Face 的標準快取，可在設定頁改位置。
- `transformers` 固定在一個測試過的開發版 commit，因為 Cohere Transcribe 2.0 還沒進正式版。

| 資料夾 | 內容 |
| --- | --- |
| `cohere_asr/` | 辨識引擎（不含介面）：讀取音訊、切段、模型、重複迴圈處理、逐字時間、切行、繁簡轉換、字幕輸出 |
| `cohere_gui/` | PySide6 / QFluentWidgets 介面 |
| `benchmarks/` | 準確度比較的腳本 |
| `packaging/` | Windows 發行版的建置 |
| `tests/` | 單元測試 |

</details>

## 授權與致謝

- 本程式源自 CheshireCC 的 [faster-whisper-GUI](https://github.com/CheshireCC/faster-whisper-GUI)，授權為 **AGPL-3.0**（見 [LICENSE](LICENSE)）。
- [Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) 由 Cohere Labs 製作（Apache-2.0），從 Hugging Face 下載，不包含在本專案中。
- 使用 [PySide6](https://doc.qt.io/qtforpython-6/)、[QFluentWidgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets)、[Silero VAD](https://github.com/snakers4/silero-vad)、[OpenCC](https://github.com/yichen0831/opencc-python)。翻譯使用 [Ollama](https://ollama.com) 和你在其中安裝的模型，各有自己的授權。
