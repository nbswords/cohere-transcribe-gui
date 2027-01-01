# coding:utf-8
"""Interface text in Traditional Chinese, Simplified Chinese and English.

Every visible string lives in STRINGS with every language; `tr(key)` returns
the active one. The language is chosen once at start-up.
"""

from typing import Dict

from PySide6.QtCore import QLocale

from subtitle_translation.languages import target_for_locale

UI_LANGUAGES = ("zh_TW", "zh_CN", "en")
_active_language = "en"

STRINGS: Dict[str, Dict[str, str]] = {
    "app.title": {
        "zh_TW": "Cohere Transcribe 語音轉字幕",
        "zh_CN": "Cohere Transcribe 语音转字幕",
        "en": "Cohere Transcribe GUI",
    },
    "app.unofficial": {
        "zh_TW": "獨立的社群專案，並非 Cohere 官方製作或背書。模型：Cohere Labs 的 Cohere Transcribe 2.0（Apache-2.0）。",
        "zh_CN": "独立的社区项目，并非 Cohere 官方制作或背书。模型：Cohere Labs 的 Cohere Transcribe 2.0（Apache-2.0）。",
        "en": "An independent community project, not made or endorsed by Cohere. "
              "Model: Cohere Transcribe 2.0 by Cohere Labs (Apache-2.0).",
    },

    # navigation
    "nav.model": {"zh_TW": "模型", "zh_CN": "模型", "en": "Model"},
    "nav.transcribe": {"zh_TW": "轉錄", "zh_CN": "转录", "en": "Transcribe"},
    "nav.results": {"zh_TW": "結果與匯出", "zh_CN": "结果与导出", "en": "Results & export"},
    "nav.settings": {"zh_TW": "設定", "zh_CN": "设置", "en": "Settings"},

    # model page
    "model.title": {"zh_TW": "模型", "zh_CN": "模型", "en": "Model"},
    "model.choice": {"zh_TW": "模型", "zh_CN": "模型", "en": "Model"},
    "model.choice.full": {
        "zh_TW": "Cohere Transcribe 2.0（2B，最準確）",
        "zh_CN": "Cohere Transcribe 2.0（2B，最准确）",
        "en": "Cohere Transcribe 2.0 (2B, most accurate)",
    },
    "model.choice.nano": {
        "zh_TW": "Cohere Transcribe 2.0 nano（0.5B，較快）",
        "zh_CN": "Cohere Transcribe 2.0 nano（0.5B，较快）",
        "en": "Cohere Transcribe 2.0 nano (0.5B, faster)",
    },
    "model.choice.local": {"zh_TW": "本機資料夾…", "zh_CN": "本机文件夹…", "en": "Local folder…"},
    "model.local_path": {"zh_TW": "模型資料夾", "zh_CN": "模型文件夹", "en": "Model folder"},
    "model.local_path.placeholder": {
        "zh_TW": "含 config.json 的資料夾",
        "zh_CN": "含 config.json 的文件夹",
        "en": "Folder containing config.json",
    },
    "model.device": {"zh_TW": "運算裝置", "zh_CN": "计算设备", "en": "Device"},
    "model.device.gpu": {
        "zh_TW": "GPU（NVIDIA CUDA 或 Apple MPS）",
        "zh_CN": "GPU（NVIDIA CUDA 或 Apple MPS）",
        "en": "GPU (NVIDIA CUDA or Apple MPS)",
    },
    "model.device.cpu": {"zh_TW": "CPU（很慢）", "zh_CN": "CPU（很慢）", "en": "CPU (slow)"},
    "model.device.no_gpu": {
        "zh_TW": "找不到可用的 NVIDIA 或 Apple GPU，將使用 CPU。",
        "zh_CN": "找不到可用的 NVIDIA 或 Apple GPU，将使用 CPU。",
        "en": "No usable NVIDIA or Apple GPU found; the CPU will be used.",
    },
    "model.precision": {"zh_TW": "精度", "zh_CN": "精度", "en": "Precision"},
    "model.precision.hint": {
        "zh_TW": "建議 bfloat16；CPU 一律使用 float32。",
        "zh_CN": "建议 bfloat16；CPU 一律使用 float32。",
        "en": "bfloat16 is recommended; the CPU always uses float32.",
    },
    "model.load": {"zh_TW": "載入模型", "zh_CN": "加载模型", "en": "Load model"},
    "model.unload": {"zh_TW": "卸載模型", "zh_CN": "卸载模型", "en": "Unload model"},
    "model.download_hint": {
        "zh_TW": "第一次載入會從 Hugging Face 下載模型（2B 約 4.3 GB，nano 約 1 GB）。",
        "zh_CN": "第一次加载会从 Hugging Face 下载模型（2B 约 4.3 GB，nano 约 1 GB）。",
        "en": "The first load downloads the model from Hugging Face (about 4.3 GB for 2B, 1 GB for nano).",
    },
    "model.status.none": {"zh_TW": "尚未載入模型", "zh_CN": "尚未加载模型", "en": "No model loaded"},
    "model.status.loading": {"zh_TW": "正在載入模型…", "zh_CN": "正在加载模型…", "en": "Loading model…"},
    "model.status.loaded": {
        "zh_TW": "已載入：{model}（{device}，{precision}）",
        "zh_CN": "已加载：{model}（{device}，{precision}）",
        "en": "Loaded: {model} ({device}, {precision})",
    },
    "model.loaded": {"zh_TW": "模型已載入", "zh_CN": "模型已加载", "en": "Model loaded"},
    "model.memory_short": {
        "zh_TW": "顯示卡只剩 {free} GB 可用記憶體，轉錄可能會變慢。可以關閉其他用到顯示卡的程式（例如遊戲），或改用 nano 模型。",
        "zh_CN": "显卡只剩 {free} GB 可用显存，转录可能会变慢。可以关闭其他占用显卡的程序（例如游戏），或改用 nano 模型。",
        "en": "Only {free} GB of graphics memory is free, so transcription may be slow. Close other programs that "
              "use the graphics card, such as games, or use the nano model.",
    },
    "model.load_failed": {"zh_TW": "模型載入失敗", "zh_CN": "模型加载失败", "en": "Could not load the model"},
    "model.not_cohere": {
        "zh_TW": "這個資料夾不是 Cohere Transcribe 模型。",
        "zh_CN": "这个文件夹不是 Cohere Transcribe 模型。",
        "en": "This folder is not a Cohere Transcribe model.",
    },

    # transcribe page
    "transcribe.title": {"zh_TW": "轉錄", "zh_CN": "转录", "en": "Transcribe"},
    "transcribe.files": {
        "zh_TW": "音訊／影片檔案（可直接拖曳進來）",
        "zh_CN": "音频／视频文件（可直接拖放进来）",
        "en": "Audio / video files (you can drag them in)",
    },
    "transcribe.add_files": {"zh_TW": "加入檔案", "zh_CN": "添加文件", "en": "Add files"},
    "transcribe.add_folder": {"zh_TW": "加入資料夾", "zh_CN": "添加文件夹", "en": "Add folder"},
    "transcribe.remove": {"zh_TW": "移除選取", "zh_CN": "移除所选", "en": "Remove selected"},
    "transcribe.clear": {"zh_TW": "清空", "zh_CN": "清空", "en": "Clear"},
    "transcribe.file_filter": {"zh_TW": "音訊與影片", "zh_CN": "音频与视频", "en": "Audio and video"},
    "transcribe.language": {"zh_TW": "語言", "zh_CN": "语言", "en": "Language"},
    "transcribe.language.auto": {"zh_TW": "自動偵測", "zh_CN": "自动检测", "en": "Detect automatically"},
    "transcribe.language.hint": {
        "zh_TW": "知道語言時請直接選擇，結果較穩定。",
        "zh_CN": "知道语言时请直接选择，结果较稳定。",
        "en": "Pick the language when you know it; results are steadier.",
    },
    "transcribe.mode": {"zh_TW": "逐字稿風格", "zh_CN": "逐字稿风格", "en": "Transcript style"},
    "transcribe.mode.verbatim": {
        "zh_TW": "逐字（保留「嗯、呃」與重複）",
        "zh_CN": "逐字（保留「嗯、呃」与重复）",
        "en": "Verbatim (keeps fillers and repeats)",
    },
    "transcribe.mode.clean": {"zh_TW": "精簡（去除贅詞）", "zh_CN": "精简（去除赘词）", "en": "Clean (removes fillers)"},
    "transcribe.vad": {
        "zh_TW": "略過靜音（語音活動偵測）",
        "zh_CN": "跳过静音（语音活动检测）",
        "en": "Skip silence (voice activity detection)",
    },
    "transcribe.vad.threshold": {"zh_TW": "偵測靈敏度門檻", "zh_CN": "检测灵敏度阈值", "en": "Detection threshold"},
    "transcribe.vad.hint": {
        "zh_TW": "門檻越低越不容易漏掉小聲的語音。",
        "zh_CN": "阈值越低越不容易漏掉小声的语音。",
        "en": "A lower threshold misses less quiet speech.",
    },
    "transcribe.chinese": {"zh_TW": "中文輸出字形", "zh_CN": "中文输出字形", "en": "Chinese characters"},
    "transcribe.chinese.as_is": {"zh_TW": "保持模型輸出", "zh_CN": "保持模型输出", "en": "As the model writes them"},
    "transcribe.chinese.traditional": {"zh_TW": "繁體中文（台灣用語）", "zh_CN": "繁体中文（台湾用语）", "en": "Traditional (Taiwan)"},
    "transcribe.chinese.simplified": {"zh_TW": "简体中文", "zh_CN": "简体中文", "en": "Simplified"},
    "transcribe.line_style": {"zh_TW": "內容", "zh_CN": "内容", "en": "Content"},
    "transcribe.line_style.speech": {"zh_TW": "說話", "zh_CN": "说话", "en": "Speech"},
    "transcribe.line_style.song": {"zh_TW": "歌曲", "zh_CN": "歌曲", "en": "Songs"},
    "transcribe.line_style.hint": {
        "zh_TW": "歌曲：拉長音不會被切成兩行。",
        "zh_CN": "歌曲：拉长音不会被切成两行。",
        "en": "Songs: a held note does not split a line.",
    },
    "transcribe.start": {"zh_TW": "開始轉錄", "zh_CN": "开始转录", "en": "Start"},
    "transcribe.cancel": {"zh_TW": "取消", "zh_CN": "取消", "en": "Cancel"},
    "transcribe.no_files": {"zh_TW": "請先加入要轉錄的檔案。", "zh_CN": "请先加入要转录的文件。", "en": "Add files to transcribe first."},
    "transcribe.file_progress": {
        "zh_TW": "第 {index}/{total} 個檔案：{name}",
        "zh_CN": "第 {index}/{total} 个文件：{name}",
        "en": "File {index} of {total}: {name}",
    },
    "transcribe.file_done": {
        "zh_TW": "完成：{name}（音檔長 {length}，{lines} 行）",
        "zh_CN": "完成：{name}（音频长 {length}，{lines} 行）",
        "en": "Done: {name} ({length} of audio, {lines} lines)",
    },
    "transcribe.file_failed": {
        "zh_TW": "失敗：{name}：{error}",
        "zh_CN": "失败：{name}：{error}",
        "en": "Failed: {name}: {error}",
    },
    "transcribe.memory_ran_short": {
        "zh_TW": "顯示卡記憶體不足，改成一次處理 {count} 段，速度會變慢。",
        "zh_CN": "显存不足，改成一次处理 {count} 段，速度会变慢。",
        "en": "Graphics memory ran out; now transcribing {count} pieces at a time, which is slower.",
    },
    "transcribe.finished": {"zh_TW": "轉錄完成", "zh_CN": "转录完成", "en": "Transcription finished"},
    "transcribe.finished_detail": {
        "zh_TW": "{done} 個檔案完成，{failed} 個失敗，共花了 {time}。",
        "zh_CN": "{done} 个文件完成，{failed} 个失败，共用时 {time}。",
        "en": "{done} files done, {failed} failed. Took {time} in all.",
    },
    "transcribe.cancelled": {"zh_TW": "已取消", "zh_CN": "已取消", "en": "Cancelled"},
    "transcribe.stage.reading_audio": {"zh_TW": "讀取音訊", "zh_CN": "读取音频", "en": "Reading audio"},
    "transcribe.stage.finding_speech": {"zh_TW": "偵測語音", "zh_CN": "检测语音", "en": "Finding speech"},
    "transcribe.stage.transcribing": {"zh_TW": "轉錄中", "zh_CN": "转录中", "en": "Transcribing"},
    "transcribe.estimating": {"zh_TW": "估算剩餘時間中…", "zh_CN": "正在估算剩余时间…", "en": "estimating time left…"},
    "transcribe.time_left": {"zh_TW": "約剩 {time}", "zh_CN": "约剩 {time}", "en": "about {time} left"},
    "time.hours_minutes": {
        "zh_TW": "{hours} 小時 {minutes} 分",
        "zh_CN": "{hours} 小时 {minutes} 分",
        "en": "{hours} h {minutes} min",
    },
    "time.minutes_seconds": {
        "zh_TW": "{minutes} 分 {seconds} 秒",
        "zh_CN": "{minutes} 分 {seconds} 秒",
        "en": "{minutes} min {seconds} s",
    },
    "time.seconds": {"zh_TW": "{seconds} 秒", "zh_CN": "{seconds} 秒", "en": "{seconds} s"},

    # results page
    "results.title": {"zh_TW": "結果與匯出", "zh_CN": "结果与导出", "en": "Results & export"},
    "results.empty": {
        "zh_TW": "還沒有轉錄結果。也可以開啟現有的字幕檔來編輯或翻譯。",
        "zh_CN": "还没有转录结果。也可以打开现有的字幕文件来编辑或翻译。",
        "en": "No transcripts yet. You can also open existing subtitle files to edit or translate them.",
    },
    "results.open_subtitles": {"zh_TW": "開啟字幕檔…", "zh_CN": "打开字幕文件…", "en": "Open subtitles…"},
    "results.subtitle_filter": {"zh_TW": "字幕檔", "zh_CN": "字幕文件", "en": "Subtitle files"},
    "results.open_failed": {
        "zh_TW": "找不到可讀的字幕：\n{names}", "zh_CN": "找不到可读取的字幕：\n{names}",
        "en": "No subtitles could be read from:\n{names}",
    },
    "results.file": {"zh_TW": "檔案", "zh_CN": "文件", "en": "File"},
    "results.col.start": {"zh_TW": "開始", "zh_CN": "开始", "en": "Start"},
    "results.col.end": {"zh_TW": "結束", "zh_CN": "结束", "en": "End"},
    "results.col.text": {"zh_TW": "文字", "zh_CN": "文本", "en": "Text"},
    "results.edit_hint": {
        "zh_TW": "雙擊儲存格即可修改文字或時間（時:分:秒.毫秒）。",
        "zh_CN": "双击单元格即可修改文本或时间（时:分:秒.毫秒）。",
        "en": "Double-click a cell to edit its text or time (h:mm:ss.mmm).",
    },
    "results.bad_time": {
        "zh_TW": "時間不正確：{value}（格式為 時:分:秒.毫秒，且開始須早於結束）",
        "zh_CN": "时间不正确：{value}（格式为 时:分:秒.毫秒，且开始须早于结束）",
        "en": "Not a valid time: {value} (use h:mm:ss.mmm, with the start before the end)",
    },
    "results.formats": {"zh_TW": "匯出格式", "zh_CN": "导出格式", "en": "Formats"},
    "results.output_dir": {"zh_TW": "輸出資料夾", "zh_CN": "输出文件夹", "en": "Output folder"},
    "results.output_dir.placeholder": {
        "zh_TW": "留空：與原始檔案相同的資料夾",
        "zh_CN": "留空：与源文件相同的文件夹",
        "en": "Empty: the source file's folder",
    },
    "results.encoding": {"zh_TW": "文字編碼", "zh_CN": "文本编码", "en": "Encoding"},
    "results.encoding.utf8": {"zh_TW": "UTF-8", "zh_CN": "UTF-8", "en": "UTF-8"},
    "results.encoding.utf8_bom": {
        "zh_TW": "UTF-8（含 BOM，舊版播放器）",
        "zh_CN": "UTF-8（含 BOM，旧版播放器）",
        "en": "UTF-8 with BOM (older players)",
    },
    "results.word_timing": {"zh_TW": "逐字時間（卡拉 OK）", "zh_CN": "逐字时间（卡拉 OK）", "en": "Word timing (karaoke)"},
    "results.word_timing.hint": {
        "zh_TW": "ASS 逐字變色（PotPlayer 等播放器），LRC 每個字標上時間（foobar2000 等音樂播放器）。",
        "zh_CN": "ASS 逐字变色（PotPlayer 等播放器），LRC 每个字标上时间（foobar2000 等音乐播放器）。",
        "en": "ASS colours each word as it is sung (PotPlayer and other players); LRC times each word (foobar2000 and other music players).",
    },
    "results.col.translation": {"zh_TW": "譯文", "zh_CN": "译文", "en": "Translation"},
    "results.subtitle_text": {"zh_TW": "字幕內容", "zh_CN": "字幕内容", "en": "Subtitle text"},
    "results.subtitle_text.original": {"zh_TW": "原文", "zh_CN": "原文", "en": "Original"},
    "results.subtitle_text.translation": {"zh_TW": "譯文", "zh_CN": "译文", "en": "Translation"},
    "results.subtitle_text.both": {
        "zh_TW": "原文＋譯文（兩行）",
        "zh_CN": "原文＋译文（两行）",
        "en": "Original + translation (two lines)",
    },
    "results.subtitle_text.hint": {
        "zh_TW": "兩行時，每段字幕上面是原文、下面是譯文。還沒翻譯的行只顯示原文。",
        "zh_CN": "两行时，每段字幕上面是原文、下面是译文。还没翻译的行只显示原文。",
        "en": "With two lines, each subtitle shows the original above its translation. "
              "Lines not yet translated show the original only.",
    },

    # translation
    "translate.target": {"zh_TW": "翻譯成", "zh_CN": "翻译成", "en": "Translate into"},
    "translate.model": {"zh_TW": "翻譯模型", "zh_CN": "翻译模型", "en": "Translation model"},
    "translate.model.hint": {
        "zh_TW": "由 Ollama 在這台電腦上執行，可以選任何已安裝的模型。",
        "zh_CN": "由 Ollama 在这台电脑上运行，可以选任何已安装的模型。",
        "en": "Runs on this computer through Ollama; any installed model can be used.",
    },
    "translate.recommended": {"zh_TW": "{name}（推薦）", "zh_CN": "{name}（推荐）", "en": "{name} (recommended)"},
    "translate.refresh": {"zh_TW": "重新整理", "zh_CN": "刷新", "en": "Refresh"},
    "translate.no_ollama": {
        "zh_TW": "找不到 Ollama。請先安裝並啟動 Ollama（ollama.com），再按「重新整理」。",
        "zh_CN": "找不到 Ollama。请先安装并启动 Ollama（ollama.com），再按“刷新”。",
        "en": "Ollama was not found. Install and start Ollama (ollama.com), then press Refresh.",
    },
    "translate.recommended_missing": {
        "zh_TW": "推薦的模型 {model} 還沒安裝。可以在終端機執行：ollama pull {model}",
        "zh_CN": "推荐的模型 {model} 还没安装。可以在终端运行：ollama pull {model}",
        "en": "The recommended model {model} is not installed. To install it, run: ollama pull {model}",
    },
    "translate.current": {"zh_TW": "翻譯此檔案", "zh_CN": "翻译此文件", "en": "Translate this file"},
    "translate.all": {"zh_TW": "翻譯全部", "zh_CN": "翻译全部", "en": "Translate all"},
    "translate.stop": {"zh_TW": "停止翻譯", "zh_CN": "停止翻译", "en": "Stop translating"},
    "translate.progress": {
        "zh_TW": "翻譯中：{name}（{done}/{total} 行）",
        "zh_CN": "翻译中：{name}（{done}/{total} 行）",
        "en": "Translating {name} ({done} of {total} lines)",
    },
    "translate.no_model": {"zh_TW": "請先選擇翻譯模型。", "zh_CN": "请先选择翻译模型。", "en": "Choose a translation model first."},
    "translate.busy": {
        "zh_TW": "轉錄進行中，完成後才能翻譯。",
        "zh_CN": "转录进行中，完成后才能翻译。",
        "en": "Transcription is running; translate when it has finished.",
    },
    "translate.running": {
        "zh_TW": "翻譯進行中，完成或停止後才能轉錄。",
        "zh_CN": "翻译进行中，完成或停止后才能转录。",
        "en": "Translation is running; transcribe when it has finished or been stopped.",
    },
    "translate.freed_memory": {
        "zh_TW": "顯示卡記憶體不夠同時放兩個模型，已先卸載轉錄模型；下次轉錄時會自動重新載入。",
        "zh_CN": "显存不够同时放两个模型，已先卸载转录模型；下次转录时会自动重新加载。",
        "en": "The graphics card cannot hold both models, so the transcription model was unloaded; "
              "it loads again on the next transcription.",
    },
    "translate.finished": {"zh_TW": "翻譯完成", "zh_CN": "翻译完成", "en": "Translation finished"},
    "translate.finished_detail": {
        "zh_TW": "已翻譯 {count} 個檔案。匯出前可以在「字幕內容」選擇原文、譯文或兩行。",
        "zh_CN": "已翻译 {count} 个文件。导出前可以在“字幕内容”选择原文、译文或两行。",
        "en": "Translated {count} files. Before exporting, choose original, translation or both under Subtitle text.",
    },
    "translate.kept_lines": {
        "zh_TW": "「{name}」已翻好的前 {count} 句有保留下來。",
        "zh_CN": "“{name}”已翻好的前 {count} 句已保留。",
        "en": "The first {count} lines of {name} were translated and are kept.",
    },
    "translate.missed_lines": {
        "zh_TW": "有 {count} 句模型翻不出來，譯文先留空，可以在表格裡自己補上：\n{lines}",
        "zh_CN": "有 {count} 句模型翻不出来，译文先留空，可以在表格里自己补上：\n{lines}",
        "en": "The model could not translate {count} lines. You can type a translation for them in the table:\n{lines}",
    },
    "translate.stopped": {"zh_TW": "已停止翻譯", "zh_CN": "已停止翻译", "en": "Translation stopped"},
    "translate.failed": {"zh_TW": "翻譯失敗", "zh_CN": "翻译失败", "en": "Translation failed"},
    "results.export_current": {"zh_TW": "匯出目前檔案", "zh_CN": "导出当前文件", "en": "Export this file"},
    "results.export_all": {"zh_TW": "匯出全部", "zh_CN": "导出全部", "en": "Export all"},
    "results.name_title": {
        "zh_TW": "為字幕檔命名（會存成 {formats}）",
        "zh_CN": "为字幕文件命名（会存成 {formats}）",
        "en": "Name the subtitles (saved as {formats})",
    },
    "results.no_format": {"zh_TW": "請至少勾選一種格式。", "zh_CN": "请至少勾选一种格式。", "en": "Pick at least one format."},
    "results.exported": {"zh_TW": "已匯出 {count} 個檔案", "zh_CN": "已导出 {count} 个文件", "en": "Exported {count} files"},
    "results.replace_title": {
        "zh_TW": "要取代 {count} 個已存在的檔案嗎？",
        "zh_CN": "要替换 {count} 个已存在的文件吗？",
        "en": "Replace {count} existing files?",
    },
    "results.export_failed": {"zh_TW": "匯出失敗", "zh_CN": "导出失败", "en": "Export failed"},

    # settings page
    "settings.title": {"zh_TW": "設定", "zh_CN": "设置", "en": "Settings"},
    "settings.ui_language": {"zh_TW": "介面語言", "zh_CN": "界面语言", "en": "Interface language"},
    "settings.ui_language.auto": {"zh_TW": "跟隨系統", "zh_CN": "跟随系统", "en": "Same as the system"},
    "settings.ui_language.restart": {
        "zh_TW": "重新啟動程式後生效。",
        "zh_CN": "重新启动程序后生效。",
        "en": "Takes effect after restarting the app.",
    },
    "settings.theme": {"zh_TW": "外觀", "zh_CN": "外观", "en": "Theme"},
    "settings.theme.auto": {"zh_TW": "跟隨系統", "zh_CN": "跟随系统", "en": "Same as the system"},
    "settings.theme.light": {"zh_TW": "淺色", "zh_CN": "浅色", "en": "Light"},
    "settings.theme.dark": {"zh_TW": "深色", "zh_CN": "深色", "en": "Dark"},
    "settings.cache_dir": {"zh_TW": "模型下載資料夾", "zh_CN": "模型下载文件夹", "en": "Model download folder"},
    "settings.cache_dir.placeholder": {
        "zh_TW": "留空：Hugging Face 預設快取（~/.cache/huggingface/hub）",
        "zh_CN": "留空：Hugging Face 默认缓存（~/.cache/huggingface/hub）",
        "en": "Empty: the default Hugging Face cache (~/.cache/huggingface/hub)",
    },
    "settings.settings_file": {
        "zh_TW": "設定檔位置：{path}",
        "zh_CN": "设置文件位置：{path}",
        "en": "Settings are saved in: {path}",
    },

    # closing the window while work runs
    "closing.title": {"zh_TW": "還沒做完，要關閉嗎？", "zh_CN": "还没做完，要关闭吗？", "en": "Close before the work is done?"},
    "closing.what_is_lost": {
        "zh_TW": "轉錄或翻譯還在進行。現在關閉會中斷，還沒匯出的內容也會不見。",
        "zh_CN": "转录或翻译还在进行。现在关闭会中断，还没导出的内容也会丢失。",
        "en": "A transcription or translation is still running. Closing now stops it, and anything not exported is lost.",
    },
    "closing.keep_running": {"zh_TW": "繼續執行", "zh_CN": "继续运行", "en": "Keep running"},
    "closing.close": {"zh_TW": "仍要關閉", "zh_CN": "仍要关闭", "en": "Close anyway"},

    # shared
    "common.error": {"zh_TW": "錯誤", "zh_CN": "错误", "en": "Error"},
    "common.choose_folder": {"zh_TW": "選擇資料夾", "zh_CN": "选择文件夹", "en": "Choose a folder"},
    "common.browse": {"zh_TW": "瀏覽…", "zh_CN": "浏览…", "en": "Browse…"},
    "common.on": {"zh_TW": "開", "zh_CN": "开", "en": "On"},
    "common.off": {"zh_TW": "關", "zh_CN": "关", "en": "Off"},
}


def set_language(language: str) -> None:
    global _active_language
    _active_language = language if language in UI_LANGUAGES else "en"


def resolve_language(setting: str) -> str:
    """The UI language for a setting value: "auto" follows the system locale."""
    if setting in UI_LANGUAGES:
        return setting
    return _language_for_locale(QLocale.system().name())


# The interface comes in fewer languages than subtitles can be translated into; the rest use English.
_INTERFACE_FOR_TARGET = {"zh-Hans": "zh_CN", "zh-Hant": "zh_TW"}


def _language_for_locale(locale_name: str) -> str:
    return _INTERFACE_FOR_TARGET.get(target_for_locale(locale_name), "en")


def tr(key: str, **values) -> str:
    text = STRINGS[key][_active_language]
    return text.format(**values) if values else text
