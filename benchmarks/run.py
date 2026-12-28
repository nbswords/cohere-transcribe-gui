"""Transcribe the benchmark set with one model setup and save the text, timing and GPU memory.

Usage: python run.py <setup> <bench_set> <results_dir>
Setups (see SETUPS and benchmarks/README.md): Cohere 2.0 and nano with this app's defaults, the
same with silence skipping on, Cohere 2.0 with short clips sent as one list, and each Whisper model
three ways: faster-whisper's true defaults, the same plus its VAD and word timestamps, and the settings
of a tuned faster-whisper-GUI setup (not that app's defaults).
"""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gpu_memory import GpuMemoryPeak  # noqa: E402  (benchmarks/ is on the path as the script folder)

UNSPACED_LANGUAGES = ("zh", "ja")


def joined(texts, lang):
    return ("" if lang in UNSPACED_LANGUAGES else " ").join(text.strip() for text in texts)


def whisper_runner(repo, **options):
    from faster_whisper import WhisperModel
    model = WhisperModel(repo, device="cuda", compute_type="float16")

    def run(item):
        segments = list(model.transcribe(item["path"], language=item["lang"], **options)[0])
        return joined([s.text for s in segments], item["lang"]), len(segments)
    return run


def vad_options():
    return dict(vad_filter=True, word_timestamps=True)


def old_gui_options():
    # A tuned faster-whisper-GUI setup, not that app's defaults (which keep compression ratio 2.4, for one).
    from faster_whisper.vad import VadOptions
    return dict(vad_filter=True, word_timestamps=True, beam_size=1, best_of=5, condition_on_previous_text=False, compression_ratio_threshold=1.4,
                log_prob_threshold=-10, no_speech_threshold=0.9, hallucination_silence_threshold=0.5,
                vad_parameters=VadOptions(threshold=0.2, min_silence_duration_ms=2000, speech_pad_ms=400))


class CollectedTranscripts:
    """Keeps every transcript of a many-file run, by file index."""

    def __init__(self):
        self.transcripts = {}

    def file_started(self, index, path):
        pass

    def stage_progress(self, index, stage, fraction):
        pass

    def file_done(self, index, transcript):
        self.transcripts[index] = transcript

    def file_failed(self, index, path, error):
        raise error

    def cancel_requested(self):
        return False


def cohere_list_runner(repo, **request_options):
    """Each language's short clips as one list, the way the app runs a list of files; long files one by one."""
    from cohere_asr.request import TranscriptionRequest
    from cohere_asr.load_options import LoadOptions
    from cohere_asr.transcriber import CohereTranscriber
    model = CohereTranscriber(LoadOptions(repo))

    def run_list(items):
        collected = CollectedTranscripts()
        request = TranscriptionRequest(language=items[0]["lang"], **request_options)
        started = time.perf_counter()
        model.transcribe_files([item["path"] for item in items], request, collected)
        seconds_each = (time.perf_counter() - started) / len(items)
        return [(joined([line.text for line in collected.transcripts[index].lines], item["lang"]),
                 len(collected.transcripts[index].lines), seconds_each) for index, item in enumerate(items)]
    return run_list


def cohere_runner(repo, **request_options):
    from cohere_asr.request import TranscriptionRequest
    from cohere_asr.load_options import LoadOptions
    from cohere_asr.transcriber import CohereTranscriber
    model = CohereTranscriber(LoadOptions(repo))

    def run(item):
        transcript = model.transcribe(item["path"], TranscriptionRequest(language=item["lang"], **request_options))
        return joined([line.text for line in transcript.lines], item["lang"]), len(transcript.lines)
    return run


def default_voice_detection():
    from cohere_asr.request import VoiceDetection
    return VoiceDetection()


LARGE_V3 = "Systran/faster-whisper-large-v3"
TURBO = "mobiuslabsgmbh/faster-whisper-large-v3-turbo"

SETUPS = {
    "cohere-2.0": lambda: cohere_runner("CohereLabs/cohere-transcribe-2.0"),
    "cohere-2.0-vad": lambda: cohere_runner("CohereLabs/cohere-transcribe-2.0", voice_detection=default_voice_detection()),
    "cohere-nano": lambda: cohere_runner("CohereLabs/cohere-transcribe-2.0-nano"),
    "cohere-nano-vad": lambda: cohere_runner("CohereLabs/cohere-transcribe-2.0-nano", voice_detection=default_voice_detection()),
    "cohere-2.0-lists": lambda: cohere_list_runner("CohereLabs/cohere-transcribe-2.0"),
    "whisper-large-v3-defaults": lambda: whisper_runner(LARGE_V3),
    "whisper-turbo-defaults": lambda: whisper_runner(TURBO),
    "whisper-large-v3-vad": lambda: whisper_runner(LARGE_V3, **vad_options()),
    "whisper-turbo-vad": lambda: whisper_runner(TURBO, **vad_options()),
    "whisper-large-v3-oldgui": lambda: whisper_runner(LARGE_V3, **old_gui_options()),
    "whisper-turbo-oldgui": lambda: whisper_runner(TURBO, **old_gui_options()),
}


LIST_SETUPS = {"cohere-2.0-lists"}


def list_groups(manifest):
    """Short clips grouped by language; each long file on its own."""
    shorts = {}
    for item in manifest:
        if item["kind"] == "short":
            shorts.setdefault(item["lang"], []).append(item)
    return list(shorts.values()) + [[item] for item in manifest if item["kind"] != "short"]


def main():
    setup, bench_set, results_dir = sys.argv[1:4]
    with open(os.path.join(bench_set, "manifest.json"), encoding="utf-8") as listing:
        manifest = [{**item, "path": os.path.join(bench_set, item["path"])} for item in json.load(listing)]

    memory = GpuMemoryPeak()
    started = time.perf_counter()
    run = SETUPS[setup]()
    load_seconds = time.perf_counter() - started
    run_lists = setup in LIST_SETUPS
    run([manifest[0]] if run_lists else manifest[0])  # warm-up, not timed

    results = []
    for group in (list_groups(manifest) if run_lists else [[item] for item in manifest]):
        if run_lists:
            outcomes = run(group)
        else:
            started = time.perf_counter()
            hyp, lines = run(group[0])
            outcomes = [(hyp, lines, time.perf_counter() - started)]
        results += [{**item, "hyp": hyp, "lines": lines, "wall": wall} for item, (hyp, lines, wall) in zip(group, outcomes)]

    os.makedirs(results_dir, exist_ok=True)
    summary = {"config": setup, "load_seconds": load_seconds, "vram_peak_mib": memory.added_mib(), "results": results}
    with open(os.path.join(results_dir, f"{setup}.json"), "w", encoding="utf-8") as out:
        json.dump(summary, out, ensure_ascii=False, indent=1)
    print(f"{setup}: load {load_seconds:.1f}s, peak GPU memory +{memory.added_mib()} MiB")


if __name__ == "__main__":
    main()
