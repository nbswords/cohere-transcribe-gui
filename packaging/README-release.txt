Cohere Transcribe GUI
=====================

Turns audio and video into subtitles with the Cohere Transcribe 2.0 speech recognition model,
entirely on your own computer.

Start
-----
1. Double-click CohereTranscribeGUI.exe.
2. Transcribe page: add files (or drag them in), pick the language, press Start.
   The first time, the model is downloaded from Hugging Face: about 4.3 GB for 2B, 1 GB for nano.
3. Results & export page: check or fix the lines, tick the formats, export.

Best with an NVIDIA graphics card with 8 GB of memory or more (nano: 4 GB) and driver 570 or newer.
Without one it runs on the processor, many times slower.
Settings and the log file (app.log) are kept in %LOCALAPPDATA%\CohereTranscribeGUI.
Interface language: Settings (gear icon, bottom left) > Interface language, then restart the app.
Translation (optional): install Ollama from https://ollama.com, run "ollama pull gemma4:e4b",
then use the translation card on the Results & export page. See the README on GitHub.

Help, source code and updates: https://github.com/nbswords/cohere-transcribe-gui


Cohere Transcribe 語音轉字幕（繁體中文）
=======================================
1. 雙擊 CohereTranscribeGUI.exe。
2. 「轉錄」頁：加入檔案（或直接拖進來），選擇語言，按「開始轉錄」。
   第一次會從 Hugging Face 下載模型：2B 約 4.3 GB，nano 約 1 GB。
3. 「結果與匯出」頁：檢查或修改字幕，勾選格式後匯出。

建議使用 NVIDIA 顯示卡：顯示記憶體 8 GB 以上（nano 為 4 GB），驅動程式 570 版以上。
沒有的話會改用 CPU 執行，速度會慢很多倍。
設定與記錄檔（app.log）存在 %LOCALAPPDATA%\CohereTranscribeGUI。
介面語言：左下角齒輪「設定」>「介面語言」，重新啟動後生效。
翻譯（選用）：從 https://ollama.com 安裝 Ollama，執行「ollama pull gemma4:e4b」，
再到「結果與匯出」頁的翻譯區使用。詳見 GitHub 上的 README。
說明、原始碼與更新：https://github.com/nbswords/cohere-transcribe-gui


Cohere Transcribe 语音转字幕（简体中文）
=======================================
1. 双击 CohereTranscribeGUI.exe。
2. “转录”页：添加文件（或直接拖放进来），选择语言，点击“开始转录”。
   第一次会从 Hugging Face 下载模型：2B 约 4.3 GB，nano 约 1 GB。
3. “结果与导出”页：检查或修改字幕，勾选格式后导出。

建议使用 NVIDIA 显卡：显存 8 GB 以上（nano 为 4 GB），驱动程序 570 版以上。
没有的话会改用 CPU 运行，速度会慢很多倍。
设置与日志文件（app.log）保存在 %LOCALAPPDATA%\CohereTranscribeGUI。
界面语言：左下角齿轮“设置” > “界面语言”，重新启动后生效。
翻译（可选）：从 https://ollama.com 安装 Ollama，运行“ollama pull gemma4:e4b”，
再到“结果与导出”页的翻译区使用。详见 GitHub 上的 README。
说明、源代码与更新：https://github.com/nbswords/cohere-transcribe-gui

License: AGPL-3.0 (see LICENSE). The model is made by Cohere Labs (Apache-2.0) and is not included.
This is an independent community project, not made or endorsed by Cohere.
