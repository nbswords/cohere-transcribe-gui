# coding:utf-8
"""The graphics card the model runs on: NVIDIA through CUDA, or Apple silicon through MPS.

The rest of the app asks for "gpu" or "cpu" and never names a backend.
"""

from typing import Optional

import torch

from .load_options import CPU, GPU


def available_backend() -> Optional[str]:
    """"cuda", "mps", or None when there is no usable graphics card."""
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return None


def torch_device(choice: str) -> torch.device:
    """The device for a GPU or CPU choice; a GPU choice falls back to the CPU when there is none."""
    if choice not in (GPU, CPU):
        raise ValueError(f"Unknown device choice: {choice!r}")
    backend = available_backend() if choice == GPU else None
    return torch.device(backend or CPU)


def release_cached_memory(device: torch.device) -> None:
    if device.type == "cuda":
        torch.cuda.empty_cache()
    elif device.type == "mps":
        torch.mps.empty_cache()


def release_all_cached_memory() -> None:
    backend = available_backend()
    if backend:
        release_cached_memory(torch.device(backend))


def free_memory_gib(device: torch.device) -> Optional[float]:
    """Graphics memory still free, or None on the CPU."""
    if device.type == "cuda":
        free_bytes, _ = torch.cuda.mem_get_info(device)
    elif device.type == "mps":
        # Apple silicon shares its memory with the rest of the system, so this is what macOS
        # recommends for the GPU, less what this app holds; other programs are not counted.
        free_bytes = torch.mps.recommended_max_memory() - torch.mps.driver_allocated_memory()
    else:
        return None
    return free_bytes / 2**30


def is_out_of_memory(error: BaseException) -> bool:
    # CUDA raises its own type; MPS raises a plain RuntimeError that says so.
    return isinstance(error, torch.cuda.OutOfMemoryError) or (
        isinstance(error, RuntimeError) and "out of memory" in str(error).lower())
