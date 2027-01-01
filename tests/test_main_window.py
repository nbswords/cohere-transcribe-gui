# coding:utf-8
"""The window's start / cancel / load lifecycle, driven offscreen with a fake model."""

import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from dataclasses import replace
from types import SimpleNamespace
from unittest import mock

if sys.platform != "darwin":  # on macOS the window needs a real native view, so the tests open one
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt, QThread, QTimer, Signal  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402
from qfluentwidgets import MessageBox  # noqa: E402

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
from subtitle_translation.chat import RunawayReply  # noqa: E402
from subtitle_translation.line_translator import LINES_PER_BATCH  # noqa: E402
from subtitle_translation.ollama import OllamaUnavailable  # noqa: E402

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

    def release(self, model, timeout=0):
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


class FakeEngineWorker(QThread):
    ready = Signal(bool)
    finds_gpu = True

    def run(self):
        time.sleep(LOAD_SECONDS)
        self.ready.emit(self.finds_gpu)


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
        engine_worker = mock.patch.object(model_session, "EngineLoadWorker", FakeEngineWorker)
        engine_worker.start()
        self.addCleanup(engine_worker.stop)
        self.folder = tempfile.TemporaryDirectory()
        self.window = MainWindow(AppSettings(), os.path.join(self.folder.name, "settings.json"))
        self.window.results_page.translation.client = FakeOllama()  # never the real server
        self.window.transcribe_page.add_paths([os.path.join(self.folder.name, "talk.wav")])

    def tearDown(self):
        # Closing with work still running ends the process, so let the fakes finish first.
        wait_until(lambda: not self.window.model.is_busy() and self.window.transcribe_worker is None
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


class ClosingWhileWorkRunsTest(WindowTestCase):
    def setUp(self):
        super().setUp()
        self.ended, self.questions = [], []
        self.window.end_process_now = lambda: self.ended.append(True)
        self.window.show()

    def close_and_answer(self, answer):
        def answer_question():
            for question in filter(MessageBox.isVisible, self.window.findChildren(MessageBox)):
                self.questions.append(question.titleLabel.text())
                answer(question)
        QTimer.singleShot(50, answer_question)
        closed = self.window.close()
        QTest.qWait(60)  # lets the timer fire when nothing was asked
        return closed

    def test_enter_and_escape_both_keep_the_work_running(self):
        for key in (Qt.Key.Key_Return, Qt.Key.Key_Escape):
            with self.subTest(key=key):
                self.press_start()
                self.assertFalse(self.close_and_answer(lambda question: QTest.keyClick(self.window.focusWidget(), key)))
                self.assertEqual(self.ended, [])
                self.assertTrue(wait_until(lambda: not self.window.transcribe_page.running))
        self.assertEqual(len(self.questions), 2)
        self.assertTrue(self.window.results_page.transcripts)

    def test_agreeing_ends_the_work(self):
        self.press_start()
        self.close_and_answer(lambda question: question.cancelButton.click())
        self.assertEqual(self.ended, [True])

    def test_a_translation_is_asked_about_too(self):
        reply_may_come = threading.Event()
        self.addCleanup(reply_may_come.set)
        translation = self.window.results_page.translation
        translation.client.chat = lambda model, prompt: str(reply_may_come.wait(5))
        self.window.results_page.add_transcript(Transcript("talk.wav", "en", 1.0, [SubtitleLine(0.0, 1.0, "hi")]))
        translation.refresh_models()
        translation.current_button.click()
        self.assertFalse(self.close_and_answer(lambda question: question.yesButton.click()))
        self.assertEqual(len(self.questions), 1)
        reply_may_come.set()

    def test_nothing_is_asked_when_no_work_runs(self):
        self.assertTrue(self.close_and_answer(lambda question: question.yesButton.click()))
        self.assertEqual(self.questions, [])


class StartupTest(unittest.TestCase):
    def test_the_window_opens_without_loading_the_engine(self):
        code = """
import sys, tempfile, os
from PySide6.QtWidgets import QApplication
from cohere_gui.main_window import MainWindow
from cohere_gui.settings import AppSettings
app = QApplication([])
window = MainWindow(AppSettings(), os.path.join(tempfile.gettempdir(), "never-saved.json"))
window.show()
app.processEvents()
print("LOADED:", [name for name in ("torch", "transformers", "av", "onnxruntime") if name in sys.modules])
"""
        result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8",
                                cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assertIn("LOADED: []", result.stdout, result.stderr)


class ProcessExitTest(unittest.TestCase):
    def test_the_process_ends_at_once_and_reports_success(self):
        code = ("import atexit; from cohere_gui.process_exit import exit_without_cleanup; "
                "atexit.register(print, 'cleanup ran', flush=True); print('before', flush=True); "
                "exit_without_cleanup(); print('after', flush=True)")
        result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                                cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assertEqual((result.returncode, result.stdout.split()), (0, ["before"]), result.stderr)


class EngineLoadTest(WindowTestCase):
    """The engine loads in the background once the window is open."""

    def test_start_works_while_the_engine_is_still_loading(self):
        self.window.model.load_engine()
        self.press_start()
        self.assertTrue(wait_until(lambda: self.window.results_page.transcripts))
        self.assertEqual(FakeLoadWorker.started_loads, 1)

    def test_closing_while_the_engine_loads_ends_at_once_with_settings_saved(self):
        self.window.model.load_engine()
        ended = []
        self.window.end_process_now = lambda: ended.append(True)
        self.window.close()
        self.assertEqual(ended, [True])
        self.assertTrue(os.path.isfile(self.window.settings_file))

    def test_the_model_page_says_so_only_when_no_gpu_is_found(self):
        for finds_gpu in (True, False):
            with self.subTest(finds_gpu=finds_gpu), mock.patch.object(FakeEngineWorker, "finds_gpu", finds_gpu):
                self.window.model.load_engine()
                self.assertTrue(wait_until(lambda: not self.window.model.is_busy()))
                self.assertEqual(self.window.model_page.no_gpu_hint.isHidden(), finds_gpu)

    def test_an_engine_that_cannot_load_is_reported_when_the_model_loads(self):
        from cohere_asr.load_options import LoadOptions
        from cohere_gui.workers import EngineLoadWorker, ModelLoadWorker
        errors, ready = [], []
        engine_worker, model_worker = EngineLoadWorker(), ModelLoadWorker(LoadOptions("model"))
        engine_worker.ready.connect(ready.append)
        model_worker.failed.connect(errors.append)
        with mock.patch.dict(sys.modules, {"cohere_asr.transcriber": None}), self.assertLogs("cohere_gui.workers", "ERROR"):
            engine_worker.run()
            model_worker.run()
        self.assertEqual(ready, [])
        self.assertEqual(len(errors), 1)
        self.assertIn("cohere_asr.transcriber", errors[0])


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

    def test_lines_the_model_could_not_translate_are_reported_with_their_times(self):
        lines = [SubtitleLine(1.0, 2.0, "hello"), SubtitleLine(65.0, 66.0, "stuck")]
        self.window.results_page.add_transcript(Transcript("talk.wav", "en", 70.0, lines))
        self.window.results_page.translation.refresh_models()
        warnings = []
        self.window._notify_warning = lambda content, **options: warnings.append(content)

        def chat(model, prompt):
            if "stuck" in prompt:
                raise RunawayReply()
            return "譯文"
        with mock.patch.object(self.window.results_page.translation.client, "chat", chat, create=True):
            with self.assertLogs("cohere_gui.workers", "WARNING") as logged:
                self.window.results_page.translation.current_button.click()
                self.assertTrue(wait_until(lambda: self.window.translate_worker is None))
        self.assertIn("65.0", logged.output[0])
        self.assertEqual([line.translation for line in lines], ["譯文", ""])
        self.assertEqual(len(warnings), 1)
        self.assertIn("talk.wav 0:01:05.000", warnings[0])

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


class ExportNameTest(WindowTestCase):
    def setUp(self):
        super().setUp()
        self.window._notify_success = lambda *args, **options: None
        for name in ("one", "two"):
            source = os.path.join(self.folder.name, f"{name}.mp4")
            self.window.results_page.add_transcript(Transcript(source, "en", 1.0, [SubtitleLine(0.0, 1.0, name)]))
        for name, box in self.window.results_page.format_boxes.items():
            box.setChecked(name in ("srt", "vtt"))
        self.suggested = []

    def export_with_answers(self, button, *typed_names):
        answers = iter(typed_names)

        def ask(parent, title, suggested, *args, **options):
            self.suggested.append(os.path.basename(suggested))
            name = next(answers)
            return (f"{self.folder.name}/{name}" if name else "", "")
        with mock.patch("cohere_gui.export_name.QFileDialog.getSaveFileName", ask):
            button.click()

    def files(self):
        return sorted(name for name in os.listdir(self.folder.name) if name.endswith((".srt", ".vtt")))

    def test_one_file_is_saved_under_the_name_the_user_types(self):
        for typed in ("two.chinese.srt", "two.chinese"):
            with self.subTest(typed=typed), mock.patch.object(MessageBox, "exec", return_value=True):
                self.export_with_answers(self.window.results_page.export_current, typed)
                self.assertEqual(self.files(), ["two.chinese.srt", "two.chinese.vtt"])
        self.assertEqual(self.suggested, ["two.srt"] * 2)

    def test_keeping_an_existing_file_goes_back_to_naming(self):
        export = self.window.results_page.export_current
        self.export_with_answers(export, "two.srt")
        with mock.patch.object(MessageBox, "exec", return_value=False) as question:
            self.export_with_answers(export, "two.srt", "second version.srt")
        self.assertEqual(question.call_count, 1)
        self.assertEqual(self.files(), ["second version.srt", "second version.vtt", "two.srt", "two.vtt"])

    def test_cancelling_the_naming_writes_nothing(self):
        self.export_with_answers(self.window.results_page.export_current, "")
        self.assertEqual(self.files(), [])

    def test_several_files_are_named_after_their_sources_without_asking(self):
        self.export_with_answers(self.window.results_page.export_all)
        self.assertEqual(self.suggested, [])
        self.assertEqual(self.files(), ["one.srt", "one.vtt", "two.srt", "two.vtt"])


class InterruptedTranslationTest(WindowTestCase):
    """A translation that ends early keeps the batches it finished."""

    def setUp(self):
        super().setUp()
        self.lines = [SubtitleLine(float(i), i + 1.0, f"line {i}", translation="old") for i in range(LINES_PER_BATCH * 3)]
        self.window.results_page.add_transcript(Transcript("talk.wav", "en", 60.0, self.lines))
        self.window.results_page.translation.refresh_models()
        self.warnings = []
        self.window._notify_warning = lambda content, **options: self.warnings.append(content)

    def translate_until_second_batch(self, on_second_batch):
        client = self.window.results_page.translation.client
        answer, prompts = client.chat, []

        def chat(model, prompt):
            prompts.append(prompt)
            if len(prompts) == 2:
                on_second_batch()
            return answer(model, prompt)
        client.chat = chat
        self.window.results_page.translation.current_button.click()
        self.assertTrue(wait_until(lambda: self.window.translate_worker is None))

    def assert_kept(self, count):
        translations = [line.translation for line in self.lines]
        self.assertEqual(translations[:count], [f"譯line {i}" for i in range(count)])
        self.assertEqual(translations[count:], ["old"] * (len(self.lines) - count))
        self.assertEqual(self.window.results_page.table.item(0, TRANSLATION_COLUMN).text(), "譯line 0")
        self.assertEqual(self.warnings, [tr("translate.kept_lines", name="talk.wav", count=count)])

    def test_a_failure_keeps_the_finished_batches(self):
        errors = []
        self.window._notify_error = lambda content, **options: errors.append(content)

        def ollama_quits():
            raise OllamaUnavailable("connection refused")
        with self.assertLogs("cohere_gui.workers", "ERROR"):
            self.translate_until_second_batch(ollama_quits)
        self.assert_kept(LINES_PER_BATCH)
        self.assertEqual(len(errors), 1)

    def test_stopping_keeps_the_finished_batches(self):
        self.translate_until_second_batch(self.window.stop_translation)
        self.assert_kept(LINES_PER_BATCH * 2)

    def test_closing_frees_the_translation_model_before_the_process_ends(self):
        happened, reply_may_come = [], threading.Event()
        self.addCleanup(reply_may_come.set)
        client = self.window.results_page.translation.client
        client.chat = lambda model, prompt: str(reply_may_come.wait(5))
        client.release = lambda model, timeout=0: happened.append("model freed")
        self.window.end_process_now = lambda: happened.append("process ended")
        self.window._agrees_to_lose_running_work = lambda: True
        self.window.results_page.translation.current_button.click()
        self.window.close()
        self.assertEqual(happened, ["model freed", "process ended"])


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
