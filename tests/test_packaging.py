# coding:utf-8
"""The app icon and the release zips."""

import os
import struct
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

from PySide6.QtGui import QGuiApplication

from cohere_gui.app_icon import WINDOWS_ICON_SIZES, app_icon, write_windows_icon

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "packaging"))
import pack_release  # noqa: E402

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class AppIconTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])

    def test_window_icon_loads(self):
        self.assertFalse(app_icon().isNull())

    def test_windows_icon_holds_every_size_as_png(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "app.ico")
            write_windows_icon(path)
            data = open(path, "rb").read()
        reserved, kind, count = struct.unpack_from("<HHH", data)
        self.assertEqual((reserved, kind, count), (0, 1, len(WINDOWS_ICON_SIZES)))
        for index, size in enumerate(WINDOWS_ICON_SIZES):
            width, height, *_, length, offset = struct.unpack_from("<BBBBHHII", data, 6 + 16 * index)
            self.assertEqual((width or 256, height or 256), (size, size))
            self.assertEqual(data[offset:offset + 8], PNG_SIGNATURE)
            self.assertLessEqual(offset + length, len(data))


class ReleaseZipTest(unittest.TestCase):
    def test_parts_stay_under_the_limit_and_rebuild_the_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            app_folder = os.path.join(folder, "App")
            contents = {"App.exe": os.urandom(300), os.path.join("_internal", "big.dll"): os.urandom(700),
                        os.path.join("_internal", "lib", "other.dll"): os.urandom(600)}
            for path, data in contents.items():
                os.makedirs(os.path.dirname(os.path.join(app_folder, path)), exist_ok=True)
                open(os.path.join(app_folder, path), "wb").write(data)

            with mock.patch.object(pack_release, "MAX_PART_BYTES", 1000), \
                    mock.patch.object(pack_release, "LARGE_FILE_BYTES", 500):
                parts = pack_release.pack(app_folder, os.path.join(folder, "release"))
            unpacked = os.path.join(folder, "unpacked")
            for part in parts:
                with zipfile.ZipFile(part) as archive:
                    archive.extractall(unpacked)

            self.assertEqual([os.path.basename(part) for part in parts],
                             ["release-part1of3.zip", "release-part2of3.zip", "release-part3of3.zip"])
            self.assertTrue(all(os.path.getsize(part) <= 1000 + 400 for part in parts))
            with zipfile.ZipFile(parts[0]) as archive:
                self.assertIn("App/App.exe", archive.namelist())
            for path, data in contents.items():
                self.assertEqual(open(os.path.join(unpacked, "App", path), "rb").read(), data)

    def test_a_small_app_is_one_zip(self):
        with tempfile.TemporaryDirectory() as folder:
            app_folder = os.path.join(folder, "App")
            os.makedirs(app_folder)
            open(os.path.join(app_folder, "App.exe"), "wb").write(b"exe")
            parts = pack_release.pack(app_folder, os.path.join(folder, "release"))
            self.assertEqual([os.path.basename(part) for part in parts], ["release.zip"])


if __name__ == "__main__":
    unittest.main()
