# coding:utf-8
"""Which model to load, where to run it and at what precision.

Kept free of torch, so the window can offer these choices before the engine is loaded.
"""

from dataclasses import dataclass
from typing import Optional

GPU = "gpu"
CPU = "cpu"

PRECISIONS = ("float16", "bfloat16", "float32")  # torch's own names for them
# The checkpoint ships in bfloat16. float16 is a little steadier across batch shapes but was
# no more accurate on real recordings, so it stays an option rather than the default.
DEFAULT_PRECISION = "bfloat16"


@dataclass(frozen=True)
class LoadOptions:
    model: str  # a Hugging Face repo id or a local model folder
    device: str = GPU  # GPU or CPU
    precision: str = DEFAULT_PRECISION
    cache_dir: Optional[str] = None  # None: the standard Hugging Face cache
