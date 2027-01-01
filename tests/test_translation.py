# coding:utf-8
"""Subtitle translation: batching, recovering from a misnumbered or untranslated reply, and the Ollama client."""

import json
import re
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from subtitle_translation.chat import RunawayReply
from subtitle_translation.line_translator import LINES_PER_BATCH, LineTranslator, TranslationStopped, shortened_repeats
from subtitle_translation.ollama import OllamaClient, OllamaUnavailable
from subtitle_translation.recommendation import is_recommended

NUMBERED = re.compile(r"^(\d+)\. (.*)$", re.MULTILINE)


class FakeModel:
    """Answers a batch prompt line by line with "T<text>", and a one-line prompt with "T<text>" too."""

    def __init__(self, misnumber_batches=False, untranslated=()):
        self.prompts = []
        self.misnumber_batches = misnumber_batches
        self.untranslated = set(untranslated)  # texts whose first answer comes back unchanged

    def __call__(self, prompt):
        self.prompts.append(prompt)
        numbered = NUMBERED.findall(prompt)
        if numbered:
            if self.misnumber_batches:
                return "1. everything merged into one line"
            return "\n".join(f"{number}. {self._answer(text)}" for number, text in numbered)
        return self._answer(prompt.rsplit("\n\n", 1)[1])

    def _answer(self, text):
        if text in self.untranslated:
            self.untranslated.discard(text)
            return text
        return f"T{text}"


class LoopingModel(FakeModel):
    """Gets stuck repeating itself on the prompts `loops_on` picks."""

    def __init__(self, loops_on):
        super().__init__()
        self.loops_on = loops_on

    def __call__(self, prompt):
        answer = super().__call__(prompt)
        if self.loops_on(prompt):
            raise RunawayReply()
        return answer


class LineTranslatorTest(unittest.TestCase):
    def test_lines_go_in_batches_and_come_back_in_order(self):
        model = FakeModel()
        texts = [f"line {number}" for number in range(LINES_PER_BATCH * 2 + 5)]
        translations = LineTranslator(model, "ja", "zh-Hant").translate(texts)
        self.assertEqual(translations, [f"T{text}" for text in texts])
        self.assertEqual(len(model.prompts), 3)
        self.assertIn("from Japanese into Traditional Chinese (Taiwan)", model.prompts[0])

    def test_each_batch_is_handed_over_as_soon_as_it_is_translated(self):
        batches = []
        LineTranslator(FakeModel(), "ja", "en").translate(["line"] * (LINES_PER_BATCH + 5), on_batch=batches.append)
        self.assertEqual(batches, [["Tline"] * LINES_PER_BATCH, ["Tline"] * 5])

    def test_a_misnumbered_batch_is_translated_line_by_line(self):
        model = FakeModel(misnumber_batches=True)
        translations = LineTranslator(model, "en", "ja").translate(["one", "two"])
        self.assertEqual(translations, ["Tone", "Ttwo"])
        self.assertEqual(len(model.prompts), 3)

    def test_a_line_left_untranslated_is_asked_for_again_on_its_own(self):
        model = FakeModel(untranslated={"こんにちは", "same"})
        translations = LineTranslator(model, "ja", "zh-Hant").translate(["こんにちは", "same", "ok"])
        self.assertEqual(translations, ["Tこんにちは", "Tsame", "Tok"])

    def test_stopping_ends_before_the_next_batch(self):
        model = FakeModel()
        texts = ["line"] * (LINES_PER_BATCH + 1)
        with self.assertRaises(TranslationStopped):
            LineTranslator(model, "ja", "en").translate(texts, should_stop=lambda: len(model.prompts) == 1)
        self.assertEqual(len(model.prompts), 1)

    def test_a_batch_that_loops_is_translated_line_by_line(self):
        model = LoopingModel(loops_on=lambda prompt: NUMBERED.search(prompt))
        self.assertEqual(LineTranslator(model, "ja", "zh-Hant").translate(["one", "two"]), ["Tone", "Ttwo"])

    def test_a_line_translated_on_its_own_is_shown_with_the_lines_around_it(self):
        model = LoopingModel(loops_on=lambda prompt: NUMBERED.search(prompt))
        texts = [f"line {number};" for number in range(LINES_PER_BATCH + 10)]
        LineTranslator(model, "ja", "en").translate(texts)
        first_of_second_batch = next(prompt for prompt in model.prompts if prompt.endswith(f"\n\n{texts[LINES_PER_BATCH]}"))
        for distance, shown in ((-6, False), (-5, True), (-1, True), (1, True), (5, True), (6, False)):
            with self.subTest(distance=distance):
                self.assertEqual(texts[LINES_PER_BATCH + distance] in first_of_second_batch, shown)

    def test_a_line_that_loops_among_the_lines_around_it_is_asked_for_without_them(self):
        model = LoopingModel(loops_on=lambda prompt: "bad" in prompt)
        self.assertEqual(LineTranslator(model, "en", "ja").translate(["one", "bad"]), ["Tone", ""])

    def test_a_batch_is_shown_how_the_one_before_it_was_translated(self):
        model = FakeModel()
        texts = [f"line {number};" for number in range(LINES_PER_BATCH * 3)]
        LineTranslator(model, "ja", "en").translate(texts)
        first, second, third = model.prompts
        self.assertNotIn("=>", first)
        self.assertIn("line 0; => Tline 0;\n", second)
        self.assertIn("line 20; => Tline 20;\n", third)
        self.assertNotIn("line 0;", third)

    def test_a_batch_that_fails_with_the_one_before_it_shown_is_tried_without_it(self):
        model = LoopingModel(loops_on=lambda prompt: "=>" in prompt)
        texts = [f"line {number};" for number in range(LINES_PER_BATCH * 2)]
        self.assertEqual(LineTranslator(model, "ja", "en").translate(texts), [f"T{text}" for text in texts])
        self.assertEqual(len(model.prompts), 3)

    def test_a_line_without_a_translation_is_not_shown_to_the_next_batch(self):
        model = LoopingModel(loops_on=lambda prompt: "bad" in prompt)
        LineTranslator(model, "en", "ja").translate(["bad"] + ["good"] * LINES_PER_BATCH)
        self.assertNotIn("bad", model.prompts[-1])

    def test_long_repeats_are_shortened_before_they_reach_the_model(self):
        model = FakeModel()
        translations = LineTranslator(model, "ja", "zh-Hant").translate(["one", "あ" * 60 + "!", "two"])
        self.assertEqual(translations, ["Tone", "Tあああああ!", "Ttwo"])
        self.assertFalse([prompt for prompt in model.prompts if "あ" * 6 in prompt])

    def test_a_line_that_always_loops_is_left_empty_and_the_rest_translated(self):
        model = LoopingModel(loops_on=lambda prompt: "bad" in prompt)
        texts = ["one", "bad", "two"] + ["more"] * LINES_PER_BATCH
        translations = LineTranslator(model, "en", "ja").translate(texts)
        self.assertEqual(translations, ["Tone", "", "Ttwo"] + ["Tmore"] * LINES_PER_BATCH)

    def test_a_reply_far_longer_than_its_line_is_not_a_translation(self):
        def model(prompt):
            return "blah " * 400
        self.assertEqual(LineTranslator(model, "en", "ja").translate(["hi"]), [""])

    def test_stopping_works_while_a_batch_goes_line_by_line(self):
        model = LoopingModel(loops_on=lambda prompt: NUMBERED.search(prompt))
        with self.assertRaises(TranslationStopped):
            LineTranslator(model, "ja", "en").translate(["line"] * 10, should_stop=lambda: len(model.prompts) == 3)
        self.assertEqual(len(model.prompts), 3)

    def test_only_long_runs_of_repeats_are_shortened(self):
        for text, shortened in (("あ" * 60, "あ" * 5), ("ああっ、" * 9 + "いや", "ああっ、" * 2 + "いや"),
                                ("ドキ" * 7, "ドキドキ"), ("두근" * 7, "두근두근"), ("ドキ" * 3, "ドキ" * 3),
                                ("ははは", "ははは"), ("10000000", "10000000")):
            with self.subTest(text=text):
                self.assertEqual(shortened_repeats(text), shortened)

    def test_any_tag_of_the_recommended_model_is_marked(self):
        self.assertTrue(is_recommended("gemma4:e4b"))
        self.assertTrue(is_recommended("gemma4:e4b-it-q4_K_M"))
        self.assertFalse(is_recommended("gemma4:e2b"))


class FakeOllamaHandler(BaseHTTPRequestHandler):
    """Like Ollama with a model that has no thinking switch: a request that sets "think" is refused."""
    requests = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeOllamaHandler.requests.append(body)
        if "think" in body:
            self._reply(400, {"error": '"plain" does not support thinking'})
        else:
            self._reply(200, {"message": {"role": "assistant", "content": "譯文"}})

    def _reply(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def handler_answering(status, body):
    class Handler(FakeOllamaHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            self._reply(status, body)
    return Handler


class OllamaClientTest(unittest.TestCase):
    def client_of(self, handler):
        server = HTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return OllamaClient(f"http://127.0.0.1:{server.server_port}")

    def test_a_reply_that_repeats_itself_is_told_apart_from_a_server_failure(self):
        looped = handler_answering(500, {"error": "prediction aborted, token repeat limit reached"})
        with self.assertRaises(RunawayReply):
            self.client_of(looped).chat("model", "ああああ")
        broken = handler_answering(500, {"error": "model runner has unexpectedly stopped"})
        with self.assertRaises(OllamaUnavailable):
            self.client_of(broken).chat("model", "原文")

    def test_a_reply_that_repeats_itself_is_asked_for_again_with_repeats_held_back(self):
        class LoopsUnlessHeldBack(FakeOllamaHandler):
            def do_POST(self):
                options = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["options"]
                if "repeat_penalty" in options:
                    self._reply(200, {"message": {"content": "譯文"}, "done_reason": "stop"})
                else:
                    self._reply(500, {"error": "prediction aborted, token repeat limit reached"})
        self.assertEqual(self.client_of(LoopsUnlessHeldBack).chat("model", "原文"), "譯文")

    def test_a_reply_cut_off_at_the_length_limit_is_a_runaway(self):
        cut_off = handler_answering(200, {"message": {"content": "啊，啊，啊"}, "done_reason": "length"})
        with self.assertRaises(RunawayReply):
            self.client_of(cut_off).chat("model", "あ、あ、あ")

    def test_characters_written_as_bytes_are_put_back_together(self):
        for written, meant in (("<0xE8><0xAB><0x82>媚", "諂媚"), ("好<0xE8><0xAB>", "好<0xE8><0xAB>")):
            with self.subTest(written=written):
                model = handler_answering(200, {"message": {"content": written}, "done_reason": "stop"})
                self.assertEqual(self.client_of(model).chat("model", "原文"), meant)

    def test_a_model_without_a_thinking_switch_is_asked_again_without_it(self):
        self.assertEqual(self.client_of(FakeOllamaHandler).chat("plain", "原文"), "譯文")
        self.assertEqual(["think" in body for body in FakeOllamaHandler.requests], [True, False])

    def test_no_server_is_reported_as_unavailable(self):
        server = HTTPServer(("127.0.0.1", 0), FakeOllamaHandler)
        port = server.server_port
        server.server_close()  # the port is now free, so nothing answers on it
        with self.assertRaises(OllamaUnavailable):
            OllamaClient(f"http://127.0.0.1:{port}").installed_models()


if __name__ == "__main__":
    unittest.main()
