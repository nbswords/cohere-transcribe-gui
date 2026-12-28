# coding:utf-8
"""End the process at once, even while a background thread is in the middle of its work."""

import os
import sys


def exit_without_cleanup() -> None:
    # On Windows os._exit still runs every DLL's cleanup, which now and then crashed the process
    # when the window was closed while another thread was loading torch's DLLs.
    if sys.platform == "win32":
        _terminate_this_process()
    os._exit(0)


def _terminate_this_process() -> None:
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel32.TerminateProcess(kernel32.GetCurrentProcess(), 0)
