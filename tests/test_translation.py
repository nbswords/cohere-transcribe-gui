# coding:utf-8
"""Subtitle translation: batching, recovering from a misnumbered or untranslated reply, and the Ollama client."""

import json
import re
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from subtitle_translation.line_translator import LINES_PER_BATCH, LineTranslator, TranslationStopped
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


class LineTranslatorTest(unittest.TestCase):
    def test_lines_go_in_batches_and_come_back_in_order(self):
        model = FakeModel()
        texts = [f"line {number}" for number in range(LINES_PER_BATCH * 2 + 5)]
        translations = LineTranslator(model, "ja", "zh-Hant").translate(texts)
        self.assertEqual(translations, [f"T{text}" for text in texts])
        self.assertEqual(len(model.prompts), 3)
        self.assertIn("from Japanese into Traditional Chinese (Taiwan)", model.prompts[0])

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


class OllamaClientTest(unittest.TestCase):
    def test_a_model_without_a_thinking_switch_is_asked_again_without_it(self):
        server = HTTPServer(("127.0.0.1", 0), FakeOllamaHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            client = OllamaClient(f"http://127.0.0.1:{server.server_port}")
            self.assertEqual(client.chat("plain", "原文"), "譯文")
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(["think" in body for body in FakeOllamaHandler.requests], [True, False])

    def test_no_server_is_reported_as_unavailable(self):
        server = HTTPServer(("127.0.0.1", 0), FakeOllamaHandler)
        port = server.server_port
        server.server_close()  # the port is now free, so nothing answers on it
        with self.assertRaises(OllamaUnavailable):
            OllamaClient(f"http://127.0.0.1:{port}").installed_models()


if __name__ == "__main__":
    unittest.main()
