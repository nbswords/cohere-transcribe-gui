"""Peak GPU memory while a benchmark setup runs."""
import subprocess, threading, time


class GpuMemoryPeak:
    """Peak GPU memory in use, polled from nvidia-smi so it also sees CTranslate2's memory."""

    def __init__(self):
        self.base = self._used()
        self.peak = self.base
        threading.Thread(target=self._poll, daemon=True).start()

    def _used(self):
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True).stdout
        return int(out.split()[0])

    def _poll(self):
        while True:
            self.peak = max(self.peak, self._used())
            time.sleep(0.2)

    def added_mib(self):
        return self.peak - self.base
