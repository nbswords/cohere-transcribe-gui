# coding:utf-8
import os
import tempfile
import unittest

from cohere_asr.subtitle_readers import UnreadableSubtitles, guess_language, read_all, read_subtitles
from cohere_asr.subtitle_writers import (RENDERERS, WORD_TIMED_RENDERERS, ExportOptions, SubtitleText,
                                         unique_base_paths, write_subtitles)
from cohere_asr.transcript import SubtitleLine, TimedWord, Transcript


class SubtitleFileTestCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.folder.cleanup()

    def write(self, name: str, data: bytes) -> str:
        path = os.path.join(self.folder.name, name)
        with open(path, "wb") as subtitle_file:
            subtitle_file.write(data)
        return path

    def lines_of(self, name: str, text: str, encoding: str = "utf-8"):
        return [(line.start, line.end, line.text, line.translation)
                for line in read_subtitles(self.write(name, text.encode(encoding))).lines]


class ReadSrtAndVttTest(SubtitleFileTestCase):
    def test_srt_cues_lose_markup_and_join_their_rows(self):
        text = ("﻿1\r\n00:00:01,500 --> 00:00:03,000\r\n<i>hello</i>\r\n{\\an8}there\r\n\r\n"
                "2\r\n01:00:00,000 --> 01:00:02,250\r\nbye\r\n")
        self.assertEqual(self.lines_of("a.srt", text),
                         [(1.5, 3.0, "hello there", ""), (3600.0, 3602.25, "bye", "")])

    def test_vtt_skips_its_header_and_notes_and_reads_short_times(self):
        text = ("WEBVTT\nLanguage: en\n\nNOTE a comment\n\n"
                "cue-1\n00:01.000 --> 00:02.500 align:start\n<c.loud>a &amp; b</c>\n")
        self.assertEqual(self.lines_of("a.vtt", text), [(1.0, 2.5, "a & b", "")])

    def test_old_japanese_encoding_is_read(self):
        text = "1\n00:00:00,000 --> 00:00:01,000\nこんにちは\n"
        transcript = read_subtitles(self.write("a.srt", text.encode("cp932")))
        self.assertEqual(transcript.lines[0].text, "こんにちは")
        self.assertEqual(transcript.language, "ja")


class RoundTripTest(SubtitleFileTestCase):
    """A file this app exported opens with the same lines and translations."""

    def setUp(self):
        super().setUp()
        words = [TimedWord(1.0, 1.5, "こん"), TimedWord(1.5, 2.0, "にちは")]
        self.transcript = Transcript(os.path.join(self.folder.name, "talk.wav"), "ja", 6.0, [
            SubtitleLine(1.0, 2.0, "こんにちは", words, translation="你好"),
            SubtitleLine(3.0, 5.5, "さようなら", translation="再見"),
        ])

    def exported(self, subtitle_format: str, renderers=RENDERERS) -> str:
        options = ExportOptions([subtitle_format], output_dir=self.folder.name, renderers=renderers,
                                text=SubtitleText.BOTH)
        [path] = write_subtitles([self.transcript], options)
        return path

    def assert_lines(self, path: str, ends) -> None:
        lines = [(line.start, line.end, line.text, line.translation) for line in read_subtitles(path).lines]
        self.assertEqual(lines, [(1.0, ends[0], "こんにちは", "你好"), (3.0, ends[1], "さようなら", "再見")])

    def test_two_line_ass_keeps_each_translation_on_its_line(self):
        self.assert_lines(self.exported("ass"), (2.0, 5.5))

    def test_karaoke_ass_reads_as_plain_text(self):
        transcript = read_subtitles(self.exported("ass", WORD_TIMED_RENDERERS))
        self.assertEqual([(line.text, line.translation) for line in transcript.lines],
                         [("こんにちは", "你好"), ("さようなら", "再見")])

    def test_two_line_lrc_keeps_its_translations_and_ends_at_the_next_line(self):
        # LRC has no end times: a line lasts until the next, and the last one five seconds.
        self.assert_lines(self.exported("lrc"), (3.0, 8.0))

    def test_word_timed_lrc_drops_the_word_times(self):
        transcript = read_subtitles(self.exported("lrc", WORD_TIMED_RENDERERS))
        self.assertEqual([line.text for line in transcript.lines], ["こんにちは", "さようなら"])
        self.assertEqual(transcript.lines[0].translation, "你好")


class LanguageAndFailureTest(SubtitleFileTestCase):
    def test_the_script_points_to_the_language(self):
        self.assertEqual(guess_language(["漢字とかな"]), "ja")
        self.assertEqual(guess_language(["안녕하세요"]), "ko")
        self.assertEqual(guess_language(["你好"]), "zh")
        self.assertEqual(guess_language(["hello"]), "")

    def test_a_file_without_cues_is_unreadable(self):
        with self.assertRaises(UnreadableSubtitles):
            read_subtitles(self.write("empty.srt", b"just some text\n"))

    def test_read_all_lists_the_files_it_could_not_read(self):
        good = self.write("good.srt", b"1\n00:00:00,000 --> 00:00:01,000\nhi\n")
        bad = self.write("bad.lrc", b"[ti:nothing timed]\n")
        missing = os.path.join(self.folder.name, "missing.srt")
        transcripts, failures = read_all([good, bad, missing])
        self.assertEqual([transcript.source_path for transcript in transcripts], [good])
        self.assertEqual(failures, [bad, missing])


class OpenedFileIsNeverOverwrittenTest(unittest.TestCase):
    def test_an_opened_subtitle_exports_under_another_name(self):
        folder = os.path.abspath("subs")
        self.assertEqual(unique_base_paths([os.path.join(folder, "movie.srt")], None),
                         [os.path.join(folder, "movie (2)")])

    def test_another_output_folder_keeps_the_name(self):
        out = os.path.abspath("out")
        self.assertEqual(unique_base_paths([os.path.abspath("subs/movie.srt")], out), [os.path.join(out, "movie")])

    def test_a_recording_beside_it_does_not_take_its_name_either(self):
        folder = os.path.abspath("subs")
        bases = unique_base_paths([os.path.join(folder, "movie.mp4"), os.path.join(folder, "movie.srt")], None)
        self.assertEqual(bases, [os.path.join(folder, "movie (2)"), os.path.join(folder, "movie (3)")])


if __name__ == "__main__":
    unittest.main()
