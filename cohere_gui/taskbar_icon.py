# coding:utf-8
"""Windows only: give the app its own taskbar entry, so it shows the app's icon and not Python's."""

import sys

RELEASE_TASKBAR_ID = "CohereTranscribeGUI.Desktop"
# A run from source keeps a separate entry, so it never mixes with an installed release.
SOURCE_TASKBAR_ID = "CohereTranscribeGUI.Development"


def use_own_taskbar_entry() -> None:
    # Without an id of its own, the window is filed under the program that started it: python.exe when
    # run from source. Must run before the first window is created.
    if sys.platform != "win32":
        return
    import ctypes

    taskbar_id = RELEASE_TASKBAR_ID if getattr(sys, "frozen", False) else SOURCE_TASKBAR_ID
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(taskbar_id)
