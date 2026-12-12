<img src="cohere_gui/assets/app_icon.svg" alt="" width="96" align="right">

# Cohere Transcribe 語音轉字幕

[English](README.md) | **繁體中文** | [简体中文](README.zh-CN.md)

一個把音訊和影片轉成字幕的桌面程式，支援 Windows（Linux 可從原始碼執行），使用開放的
[Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) 語音辨識模型。
全部在你自己的電腦上執行，不會上傳任何檔案。

這是獨立的社群專案，並非 Cohere 官方製作或背書。

![「結果與匯出」頁，顯示一段英文錄音的字幕](docs/images/results-zh_TW.png)

## 下載與執行

1. 打開[最新版本](https://github.com/nbswords/cohere-transcribe-gui/releases/latest)，同一版本的**每一個** .zip 檔都要下載：
   `CohereTranscribeGUI-…-cu128-part1of2.zip` 和 `…-part2of2.zip`（檔名會寫共有幾個）。程式太大，GitHub 無法放成單一檔案，
   所以分成幾個一般的 .zip 檔，不需要另外安裝軟體。
2. 把**每一個** .zip 都解壓縮到**同一個**資料夾，例如 `C:\Apps`：在檔案上按右鍵，選 **全部解壓縮…**，
   目的地填這個資料夾，每個檔案都做一次。每個 .zip 各裝同一個 `CohereTranscribeGUI` 資料夾的一部分，合起來才是完整的程式。
3. 打開解壓出來的 `CohereTranscribeGUI` 資料夾，雙擊 **CohereTranscribeGUI.exe**。
   如果 Windows 顯示「Windows 已保護您的電腦」，按 **其他資訊 > 仍要執行**：這個程式沒有數位簽章。
4. 加入檔案後按 **開始轉錄**。第一次會從 Hugging Face 下載模型（2B 約 4.3 GB，nano 約 1 GB），所以第一次會比較久。

需要：

- Windows 10 或 11（64 位元）。
- NVIDIA 顯示卡：2B 模型需 8 GB 以上顯示記憶體（實際約用 6 GB），nano 需 4 GB；驅動程式 570 版以上（CUDA 12.8）。
  沒有 NVIDIA 顯示卡也能用 CPU 執行，但會慢很多倍。
- 安裝時約需 13 GB 可用空間：下載檔 3.2 GB、程式 5.3 GB、模型最多 4.3 GB。解壓後可刪掉下載的 .zip 檔，剩約 10 GB。

## 功能

- 批次轉錄音訊與影片檔（mp3、wav、m4a、flac、mp4、mkv、mov 等）。
- 可選 **Cohere Transcribe 2.0**（2B，即 20 億個參數：較大、最準確）或 **2.0 nano**（0.5B：較小、較快），也可以載入本機的模型資料夾。
- 支援 14 種語言：阿拉伯語、中文、荷蘭語、英語、法語、德語、希臘語、義大利語、日語、韓語、波蘭語、葡萄牙語、西班牙語、越南語，也能自動偵測語言。
- 兩種逐字稿風格：**逐字**（保留「嗯、呃」與重複）和 **精簡**（去除贅詞）。
- 為每個詞標上時間，再依句尾、停頓與長度切行，字幕讀起來自然。
- 可把中文輸出轉成繁體中文（台灣用語）或簡體中文。
- 匯出前可以在表格裡直接修改文字和時間。
- 匯出 **SRT、VTT、TXT、LRC、ASS、SMI**，編碼為 UTF-8；只有在較舊的播放器把中文或日文顯示成亂碼時，才改選含 BOM 的 UTF-8。
- 介面有英文、繁體中文和簡體中文。

不包含說話者標記與翻譯，因為模型本身不提供這兩項功能。

## 使用方式

![「轉錄」頁](docs/images/transcribe-zh_TW.png)

各頁面在視窗左側的導覽列，按最上方的 **≡** 可以顯示頁面名稱。

1. **轉錄**（麥克風圖示）：加入檔案或資料夾，也可以直接拖進視窗。選擇語言和逐字稿風格，按 **開始轉錄**。
   進度列會顯示目前的步驟和預估剩餘時間。
2. **結果與匯出**（鉛筆圖示）：選擇檔案查看字幕，雙擊儲存格即可修改文字或時間。勾選要的格式，匯出目前檔案或全部。
   除非另外指定輸出資料夾，字幕會存在原始檔案旁邊。
3. **模型**（機器人圖示）：選擇模型、運算裝置（GPU 或 CPU）和精度，載入或卸載。按 **開始轉錄** 時若還沒載入，會自動載入選定的模型。
4. **設定**（左下角齒輪圖示）：介面語言、淺色或深色外觀，以及模型下載位置。介面語言要重新啟動程式後才會生效。

設定按使用者分開儲存在 `%LOCALAPPDATA%\CohereTranscribeGUI\settings.json`，記錄檔 `app.log` 也在同一個資料夾。
除非另外指定，模型會放在 Hugging Face 的標準快取（`%USERPROFILE%\.cache\huggingface\hub`）。

## 使用建議

- 知道語言時請**直接選擇語言**。自動偵測可以用，但指定語言的結果更穩定。
- **略過靜音** 預設關閉。開啟後，靜音很多的長錄音可以省時間，但靜音偵測可能會漏掉小聲或耳語的語音；
  漏掉小聲語音時，可以調低偵測門檻。
- 遇到很長的笑聲、歌聲或拉長的聲音時，模型有時會卡住、一直重複同一個音。程式會偵測到並把那一段切成兩半重新轉錄，
  再把殘留的重複刪掉。這類錄音會花比較久的時間。
- 顯示記憶體較小，或速度比極致準確度更重要時，可以改用 **nano**。
- **精度** 請維持 bfloat16。float16 是給不支援 bfloat16 的較舊顯示卡用的（GTX 10、16 系列與 RTX 20 系列）；在我們的測試中它並沒有比較準。

## 疑難排解

| 問題 | 解決方式 |
| --- | --- |
| 模型下載失敗或很慢 | 確認網路連線後再按一次 **開始轉錄**，下載會接續。無法連到 Hugging Face 的地區，可改用鏡像站：在「命令提示字元」執行一次 `setx HF_ENDPOINT https://hf-mirror.com`，再啟動程式。 |
| 出現「CUDA out of memory」 | 關掉其他使用顯示卡的程式，或在 **模型** 頁改用 nano。 |
| 程式只用 CPU | 把 NVIDIA 驅動程式更新到 570 版以上。找不到可用的 GPU 時，**模型** 頁會顯示提示。 |
| 進度列停住一段時間 | 通常是一段笑聲或重複的聲音正在重新轉錄，會自己繼續。 |
| 其他問題 | 查看 `%LOCALAPPDATA%\CohereTranscribeGUI\app.log`。回報問題時請附上這個檔案，但先刪掉裡面列出的檔名與資料夾名稱。 |

## 與 Whisper 的比較

以 FLEURS（一套公開的朗讀句子錄音）的五種語言、一張 RTX 4070 Ti 實測。英文和西班牙文是詞錯誤率，中日韓是字錯誤率，越低越好。
測試方法、所有設定與測試的限制見 [benchmarks/](benchmarks/README.md)（英文）。

| | 錯誤率，10–14 分鐘長檔（英 / 西 / 中 / 日 / 韓） | 長檔速度 | 300 個短檔 |
| --- | --- | --- | --- |
| Whisper large-v3（faster-whisper） | 19.5% / 20.0% / 44.9% / 36.1% / 33.8% | 即時的 7 倍 | 230 秒 |
| Whisper large-v3-turbo | 12.2% / 4.3% / 10.6% / 13.6% / 17.7% | 48 倍 | 86 秒 |
| **Cohere Transcribe 2.0（本程式）** | **6.4% / 3.5% / 7.5% / 4.4% / 3.4%** | **87 倍** | **56 秒** |
| Cohere Transcribe 2.0 nano | 7.1% / 4.1% / 9.4% / 6.4% / 3.7% | 152 倍 | |

短檔的差距比較小（Cohere 2.0：5.5% / 2.7% / 7.6% / 3.3% / 3.2%；Whisper large-v3：7.4% / 4.4% / 7.9% / 4.9% / 4.3%）。
長檔中 Whisper 會整句漏掉或重複。

FLEURS 是乾淨的朗讀語音；有雜音、音樂或日常對話的錄音，模型之間的排名可能不同。

## 從原始碼執行

需要 [uv](https://docs.astral.sh/uv/)（`winget install astral-sh.uv`）和 git。

```powershell
git clone https://github.com/nbswords/cohere-transcribe-gui.git
cd cohere-transcribe-gui
.\setup_env.ps1                  # NVIDIA 驅動程式 570 版以上
# .\setup_env.ps1 -Torch cu126   # NVIDIA 驅動程式較舊
# .\setup_env.ps1 -Torch cpu     # 沒有 NVIDIA 顯示卡
.\run_gui.ps1
```

**Linux** 改用 shell 腳本（安裝 uv：`curl -LsSf https://astral.sh/uv/install.sh | sh`）：

```bash
git clone https://github.com/nbswords/cohere-transcribe-gui.git
cd cohere-transcribe-gui
./setup_env.sh                    # NVIDIA 驅動程式 570 版以上
# ./setup_env.sh --torch cu126    # NVIDIA 驅動程式較舊
# ./setup_env.sh --torch cpu      # 沒有 NVIDIA 顯示卡
./run_gui.sh
```

如果在 X11 桌面打不開視窗，錯誤訊息提到 "xcb"，請安裝 Qt 需要的系統套件：`sudo apt install libxcb-cursor0`
（Debian、Ubuntu）。設定和 `app.log` 存在 `~/.config/CohereTranscribeGUI`。Linux 沒有提供下載版；建置腳本只支援 Windows。

兩個安裝腳本都會建立 `.venv` 資料夾，內含 Python 3.12、PyTorch 和其他相依套件。
Cohere Transcribe 2.0 需要開發中版本的 `transformers`，已固定在測試過的版本。

執行測試：`.venv\Scripts\python -m unittest discover tests`（Linux：`.venv/bin/python`），都不需要模型或 GPU。

自己建置發行版：執行 `.\packaging\build_exe.ps1 -Version 1.0.0`，程式資料夾和發行用的 .zip 檔會輸出到 `dist\`。

| 資料夾 | 內容 |
| --- | --- |
| `cohere_asr/` | 辨識引擎（不含介面程式碼）：讀取音訊、切段、模型、重複迴圈恢復、逐字時間、切行、繁簡轉換、字幕輸出。 |
| `cohere_gui/` | PySide6 / QFluentWidgets 介面：每個頁面一個模組，另有設定、翻譯與背景執行緒。 |
| `benchmarks/` | 上方比較所用的腳本。 |
| `packaging/` | Windows 發行版的 PyInstaller 建置。 |
| `tests/` | 單元測試。 |

## 致謝與授權

- 本程式源自 CheshireCC 的 [faster-whisper-GUI](https://github.com/CheshireCC/faster-whisper-GUI)，沿用其授權：**AGPL-3.0**（見 [LICENSE](LICENSE)）。
- [Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) 由 Cohere Labs 製作，以 Apache-2.0 授權釋出。
  模型從 Hugging Face 下載，不包含在本專案或發行版中。
- 介面使用 [PySide6](https://doc.qt.io/qtforpython-6/) 與 [QFluentWidgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets)；
  靜音偵測使用 [Silero VAD](https://github.com/snakers4/silero-vad)，繁簡轉換使用 [OpenCC](https://github.com/yichen0831/opencc-python)。
