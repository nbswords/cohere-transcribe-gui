# coding:utf-8
"""The window's start / cancel / load lifecycle, driven offscreen with a fake model."""

import os
import re
import sys
import tempfile
import time
import unittest
from dataclasses import replace
from types import SimpleNamespace

if sys.platform != "darwin":  # on macOS the window needs a real native view, so the tests open one
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QThread, Signal  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import cohere_gui.model_session as model_session  # noqa: E402
from cohere_asr.progress import Stage  # noqa: E402
from cohere_asr.shared_batches import Cancelled  # noqa: E402
from cohere_asr.subtitle_writers import WORD_TIMED_RENDERERS, SubtitleText, write_subtitles  # noqa: E402
from cohere_asr.transcript import SubtitleLine, Transcript  # noqa: E402
from cohere_gui.i18n import set_language, tr  # noqa: E402
from cohere_gui.main_window import MainWindow  # noqa: E402
from cohere_gui.results_page import TRANSLATION_COLUMN  # noqa: E402
from cohere_gui.model_page import LOCAL_FOLDER_CHOICE  # noqa: E402
from cohere_gui.settings import AppSettings  # noqa: E402
from cohere_gui.widgets import select_by_data  # noqa: E402
from cohere_gui.workers import TranscribeWorker  # noqa: E402

APP = QApplication.instance() or QApplication([])
LOAD_SECONDS = 0.3


class FakeTranscriber:
    device = SimpleNamespace(type="cpu")
    dtype = "torch.float32"

    def is_short_of_graphics_memory(self):
        return False

    def free_graphics_memory_gib(self):
        return None

    def transcribe_files(self, paths, request, events):
        for index, path in enumerate(paths):
            events.file_started(index, path)
            time.sleep(0.05)
            if events.cancel_requested():
                raise Cancelled()
            events.stage_progress(index, Stage.TRANSCRIBING, 1.0)
            events.file_done(index, Transcript(path, "en", 1.0, [SubtitleLine(0.0, 1.0, "hello")]))


class FakeOllama:
    """Stands in for the Ollama server: answers each numbered line with "譯" before it."""

    def installed_models(self):
        return ["qwen3.5:4b", "gemma4:e4b"]

    def chat(self, model, prompt):
        return "\n".join(f"{number}. 譯{text}" for number, text in re.findall(r"^(\d+)\. (.*)$", prompt, re.MULTILINE))

    def release(self, model):
        pass


class FakeLoadWorker(QThread):
    loaded = Signal(object)
    failed = Signal(str)
    started_loads = 0

    def __init__(self, options, parent=None):
        super().__init__(parent)
        FakeLoadWorker.started_loads += 1

    def run(self):
        time.sleep(LOAD_SECONDS)
        self.loaded.emit(FakeTranscriber())


def wait_until(condition, seconds=5.0):
    deadline = time.time() + seconds
    while not condition() and time.time() < deadline:
        APP.processEvents()
        time.sleep(0.01)
    return condition()


class WindowTestCase(unittest.TestCase):
    ui_language = "en"

    def setUp(self):
        set_language(self.ui_language)
        self.real_worker = model_session.ModelLoadWorker
        model_session.ModelLoadWorker = FakeLoadWorker
        FakeLoadWorker.started_loads = 0
        self.folder = tempfile.TemporaryDirectory()
        self.window = MainWindow(AppSettings(), os.path.join(self.folder.name, "settings.json"))
        self.window.results_page.translation.client = FakeOllama()  # never the real server
        self.window.transcribe_page.add_paths([os.path.join(self.folder.name, "talk.wav")])

    def tearDown(self):
        # Closing with work still running ends the process, so let the fakes finish first.
        wait_until(lambda: not self.window.model.is_loading() and self.window.transcribe_worker is None
                   and self.window.translate_worker is None)
        self.window.close()
        model_session.ModelLoadWorker = self.real_worker
        set_language("en")
        self.folder.cleanup()

    def press_start(self):
        self.window.transcribe_page.start_button.click()


class LifecycleTest(WindowTestCase):
    def test_title_bar_shows_the_app_icon(self):
        self.assertFalse(self.window.titleBar.iconLabel.pixmap().isNull())

    def test_start_loads_the_model_then_transcribes(self):
        self.press_start()
        self.assertTrue(wait_until(lambda: self.window.results_page.transcripts))
        self.assertTrue(wait_until(lambda: not self.window.transcribe_page.running))
        self.assertEqual(FakeLoadWorker.started_loads, 1)

    def test_the_log_gives_each_file_its_audio_length_and_the_batch_its_total_time(self):
        self.press_start()
        self.assertTrue(wait_until(lambda: not self.window.transcribe_page.running and self.window.results_page.transcripts))
        log_lines = self.window.transcribe_page.log.toPlainText().splitlines()
        self.assertEqual(log_lines[0], "Done: talk.wav (1 s of audio, 1 lines)")
        self.assertRegex(log_lines[-1], r"^1 files done, 0 failed\. Took \d+ s in all\.$")

    def test_cancel_while_loading_starts_no_batch(self):
        self.press_start()
        self.press_start()  # the button now reads Cancel
        self.assertFalse(self.window.transcribe_page.running)
        self.assertTrue(wait_until(lambda: self.window.model.transcriber is not None))
        APP.processEvents()
        self.assertIsNone(self.window.transcribe_worker)
        self.assertEqual(self.window.results_page.transcripts, {})

    def test_start_during_a_model_page_load_loads_once(self):
        self.window.model_page.load_button.click()
        self.press_start()
        self.assertTrue(wait_until(lambda: self.window.results_page.transcripts))
        self.assertEqual(FakeLoadWorker.started_loads, 1)

    def test_an_invalid_local_folder_leaves_start_usable(self):
        select_by_data(self.window.model_page.model_choice, LOCAL_FOLDER_CHOICE)
        self.window.model_page.local_folder.set_folder(self.folder.name)  # no config.json in it
        self.press_start()
        self.assertFalse(self.window.transcribe_page.running)
        self.assertIsNone(self.window.pending_batch)
        self.assertEqual(FakeLoadWorker.started_loads, 0)

    def test_finished_workers_let_go_of_the_model(self):
        self.press_start()
        self.assertTrue(wait_until(lambda: self.window.results_page.transcripts))
        self.assertTrue(wait_until(lambda: self.window.transcribe_worker is None))
        for worker in self.window.findChildren(TranscribeWorker):
            self.assertIsNone(worker.transcriber)

    def test_closing_during_a_load_ends_at_once_with_settings_saved(self):
        self.window.model_page.load_button.click()
        ended = []
        self.window.end_process_now = lambda: ended.append(True)
        self.window.close()
        self.assertEqual(ended, [True])
        self.assertTrue(os.path.isfile(os.path.join(self.folder.name, "settings.json")))

    def test_start_reloads_when_another_model_is_chosen(self):
        self.press_start()
        self.assertTrue(wait_until(lambda: self.window.results_page.transcripts))
        self.assertTrue(wait_until(lambda: not self.window.transcribe_page.running))
        select_by_data(self.window.model_page.model_choice, "CohereLabs/cohere-transcribe-2.0-nano")
        self.press_start()
        self.assertTrue(wait_until(lambda: FakeLoadWorker.started_loads == 2))


class StartFixesTheBatchTest(WindowTestCase):
    def test_files_changed_while_the_model_loads_do_not_join_the_batch(self):
        self.press_start()
        self.window.transcribe_page.file_list.clear()
        self.window.transcribe_page.add_paths([os.path.join(self.folder.name, "later.wav")])
        self.assertTrue(wait_until(lambda: self.window.results_page.transcripts))
        self.assertEqual([os.path.basename(path) for path in self.window.results_page.transcripts], ["talk.wav"])

    def test_a_dropped_folder_adds_its_media_files(self):
        media = os.path.join(self.folder.name, "media")
        os.makedirs(media)
        for name in ("b.mp3", "a.wav", "notes.txt"):
            open(os.path.join(media, name), "w").close()
        self.window.transcribe_page.file_list.clear()
        self.window.transcribe_page.add_paths([media])
        self.assertEqual([os.path.basename(path) for path in self.window.transcribe_page.paths()], ["a.wav", "b.mp3"])


class ResultsChoiceTest(WindowTestCase):
    def test_recordings_with_the_same_name_get_distinct_entries(self):
        first, second = os.path.join("day1", "talk.wav"), os.path.join("day2", "talk.wav")
        for path in (first, os.path.join("day1", "intro.wav"), second):
            self.window.results_page.add_transcript(Transcript(path, "en", 1.0, [SubtitleLine(0.0, 1.0, path)]))
        choice = self.window.results_page.file_choice
        self.assertEqual([choice.itemText(i) for i in range(choice.count())], [first, "intro.wav", second])
        choice.setCurrentIndex(choice.findText(second))
        self.assertEqual(choice.currentData(), second)


class ResultsEditTest(WindowTestCase):
    def test_a_start_after_the_end_is_rejected(self):
        line = SubtitleLine(1.0, 2.0, "hello")
        self.window.results_page.add_transcript(Transcript("talk.wav", "en", 3.0, [line]))
        self.window.results_page.table.item(0, 0).setText("0:00:09.000")
        self.assertEqual(line.start, 1.0)
        self.assertEqual(self.window.results_page.table.item(0, 0).text(), "0:00:01.000")

    def test_translating_waits_for_a_transcript(self):
        panel = self.window.results_page.translation
        self.assertFalse(panel.current_button.isEnabled())
        self.assertFalse(panel.all_button.isEnabled())
        self.window.results_page.add_transcript(Transcript("talk.wav", "en", 1.0, [SubtitleLine(0.0, 1.0, "hi")]))
        self.assertTrue(panel.current_button.isEnabled())
        self.assertTrue(panel.all_button.isEnabled())

    def test_translating_fills_the_translation_column_and_exports_two_lines(self):
        self.press_start()
        self.assertTrue(wait_until(lambda: not self.window.transcribe_page.running and self.window.results_page.transcripts))
        results = self.window.results_page
        results.translation.refresh_models()
        self.assertEqual(results.translation.model.itemText(0), tr("translate.recommended", name="gemma4:e4b"))
        results.translation.current_button.click()
        self.assertTrue(wait_until(lambda: self.window.translate_worker is None))
        self.assertFalse(results.table.isColumnHidden(TRANSLATION_COLUMN))
        self.assertEqual(results.table.item(0, TRANSLATION_COLUMN).text(), "譯hello")
        select_by_data(results.subtitle_text, SubtitleText.BOTH.value)
        options = replace(results.export_options(), formats=["txt"], output_dir=self.folder.name, encoding="utf-8")
        [path] = write_subtitles(results.all_transcripts(), options)
        with open(path, encoding="utf-8") as exported:
            self.assertEqual(exported.read(), "hello\n譯hello\n")

    def test_an_opened_subtitle_file_can_be_translated_and_exported_beside_it(self):
        srt = os.path.join(self.folder.name, "movie.srt")
        broken = os.path.join(self.folder.name, "broken.srt")
        with open(srt, "w", encoding="utf-8") as subtitle_file:
            subtitle_file.write("1\n00:00:01,000 --> 00:00:02,000\nhello\n")
        with open(broken, "w", encoding="utf-8") as subtitle_file:
            subtitle_file.write("no cues here\n")
        self.window.open_subtitles([srt, broken])
        results = self.window.results_page
        self.assertEqual(list(results.transcripts), [srt])
        results.translation.refresh_models()
        results.translation.current_button.click()
        self.assertTrue(wait_until(lambda: self.window.translate_worker is None))
        self.assertEqual(results.table.item(0, TRANSLATION_COLUMN).text(), "譯hello")
        options = replace(results.export_options(), formats=["srt"], output_dir="")
        [path] = write_subtitles(results.all_transcripts(), options)
        self.assertEqual(os.path.basename(path), "movie (2).srt")

    def test_the_word_timing_switch_exports_word_timed_files(self):
        self.window.results_page.word_timing.setChecked(True)
        self.assertIs(self.window.results_page.export_options().renderers, WORD_TIMED_RENDERERS)


class ChineseInterfaceTest(WindowTestCase):
    ui_language = "zh_TW"

    def test_switch_labels_are_translated(self):
        switch = self.window.transcribe_page.use_voice_detection
        self.assertEqual((switch.onText, switch.offText), ("開", "關"))


class WidgetTranslationTest(unittest.TestCase):
    def test_the_navigation_tooltips_follow_the_interface_language(self):
        from cohere_gui.widget_translations import install_widget_translators
        set_language("zh_TW")
        translators = install_widget_translators(APP, "zh_TW")
        folder = tempfile.TemporaryDirectory()
        try:
            window = MainWindow(AppSettings(), os.path.join(folder.name, "settings.json"))
            self.assertEqual(window.navigationInterface.panel.menuButton.toolTip(), "打開導航")
            window.close()
        finally:
            for translator in translators:
                APP.removeTranslator(translator)
            set_language("en")
            folder.cleanup()


if __name__ == "__main__":
    unittest.main()
