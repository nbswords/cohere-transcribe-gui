# coding:utf-8
"""What the translator needs from a language model, whichever program serves it."""

from typing import Callable

Chat = Callable[[str], str]  # takes a prompt, returns the model's reply; may raise RunawayReply


class RunawayReply(Exception):
    """The model got stuck repeating itself, so its reply is no use; other prompts still work."""
