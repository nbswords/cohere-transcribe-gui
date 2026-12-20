# coding:utf-8
"""Which Ollama model to suggest. Any installed model can be chosen; this is only the starting point."""

# Measured on 300 FLORES+ sentences, Japanese to Traditional Chinese (Taiwan), through this app's translation
# code (benchmarks/translation.md): chrF 26.0 against 22.3 for Qwen 3.5 4B and 20.6 for Tiny Aya Water, higher
# on 200 and 223 of the 300 sentences, and in about half their time. Other language pairs were not measured;
# it is suggested for them as the best small multilingual model tested.
RECOMMENDED_MODEL = "gemma4:e4b"
# Ollama held 3.3 GB of graphics memory for it with a context of 8192 tokens; the rest is margin.
MEMORY_FOR_TRANSLATION_GIB = 4.0


def is_recommended(model_name: str) -> bool:
    """Ollama lists a model by its full tag; "gemma4:e4b" and "gemma4:e4b-it-q4_K_M" are both the one suggested."""
    return model_name == RECOMMENDED_MODEL or model_name.startswith(RECOMMENDED_MODEL + "-")
