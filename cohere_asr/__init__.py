# coding:utf-8
"""Speech-to-subtitles engine for Cohere Transcribe 2.0, with no GUI code.

Import submodules directly: `transcriber` pulls in torch and transformers,
which lightweight modules such as `model_ids` must not drag in.
"""

import os

# On Apple silicon, an operation MPS lacks runs on the CPU instead of failing the run.
# PyTorch reads this when it loads, and every torch import in the app goes through this package.
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
