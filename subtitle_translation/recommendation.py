# coding:utf-8
"""Which Ollama model to suggest. Any installed model can be chosen; this is only the starting point."""

# One model for every target language: on 12 language pairs of 200 FLORES+ sentences each, through this app's
# translation code, it had the highest chrF on 11 and the highest mean for every target, against TranslateGemma,
# Qwen 3.5 4B and Tiny Aya Water, and left the fewest lines untranslated (benchmarks/translation.md).
RECOMMENDED_MODEL = "gemma4:e4b"
# Ollama held 3.3 GB of graphics memory for it with a context of 8192 tokens; the rest is margin.
MEMORY_FOR_TRANSLATION_GIB = 4.0


def is_recommended(model_name: str) -> bool:
    """Ollama lists a model by its full tag; "gemma4:e4b" and "gemma4:e4b-it-q4_K_M" are both the one suggested."""
    return model_name == RECOMMENDED_MODEL or model_name.startswith(RECOMMENDED_MODEL + "-")
