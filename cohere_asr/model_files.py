# coding:utf-8
"""Find or download the model files Cohere Transcribe loads from."""

import os
from typing import Optional

from huggingface_hub import snapshot_download

from .model_ids import TESTED_REVISIONS

# Skips the model repo's README images and test audio.
MODEL_FILE_PATTERNS = ["*.json", "*.safetensors", "*.jinja", "alignment_tokenizer/*"]


def local_model_dir(model: str, cache_dir: Optional[str]) -> str:
    """The folder to load `model` (a local folder or a Hugging Face repo id) from, downloading it if needed."""
    # Loading by repo id with local_files_only makes transformers miss the
    # alignment_tokenizer/ subfolder and silently use the wrong vocabulary,
    # so always load from a folder on disk.
    if os.path.isdir(model):
        return model
    revision = TESTED_REVISIONS.get(model)  # None for other repos: their latest files
    try:
        return snapshot_download(model, revision=revision, cache_dir=cache_dir, allow_patterns=MODEL_FILE_PATTERNS)
    except Exception as download_error:
        # Offline: fall back to what is already in the cache. If that is missing too, the download
        # error (no network, full disk, no permission) is the one that explains the failure.
        try:
            return snapshot_download(
                model, revision=revision, cache_dir=cache_dir, allow_patterns=MODEL_FILE_PATTERNS,
                local_files_only=True,
            )
        except Exception:
            raise download_error from None
