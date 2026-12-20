# coding:utf-8
"""Print the tables of benchmarks/translation.md from the JSON that translate.py writes.

usage: python benchmarks/translation_report.py <flores_plus_devtest_dir> <results.json>
"""

import json
import math
import os
import sys

import sacrebleu

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from translate import load_flores  # noqa: E402


def sign_test_p(wins, losses):
    """Two-sided exact sign test: how likely a split at least this uneven is by chance."""
    n, k = wins + losses, min(wins, losses)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def main():
    folder, results_path = sys.argv[1], sys.argv[2]
    with open(results_path, encoding="utf-8") as results_file:
        results = json.load(results_file)
    reference = load_flores(folder, "cmn_Hant", len(results[0]["output"]))

    print(f"## Scores ({len(reference)} sentences)\n")
    print("| Model | chrF | Lines still in Japanese | Simplified characters | Misnumbered batches | Seconds |")
    print("| --- | --- | --- | --- | --- | --- |")
    for result in results:
        print(f"| {result['model']} | {result['chrf']} | {result['left_in_japanese']} | "
              f"{100 * result['simplified_share']:.1f}% | {result['misnumbered_batches']} | {result['seconds']} |")

    best = max(results, key=lambda result: result["chrf"])
    best_scores = [sacrebleu.sentence_chrf(line, [ref]).score for line, ref in zip(best["output"], reference)]
    print(f"\n## {best['model']} against each other model, sentence by sentence\n")
    print(f"| Other model | {best['model']} higher | {best['model']} lower | Equal | Sign test p |")
    print("| --- | --- | --- | --- | --- |")
    for other in results:
        if other is best:
            continue
        other_scores = [sacrebleu.sentence_chrf(line, [ref]).score for line, ref in zip(other["output"], reference)]
        wins = sum(b > o for b, o in zip(best_scores, other_scores))
        losses = sum(b < o for b, o in zip(best_scores, other_scores))
        print(f"| {other['model']} | {wins} | {losses} | {len(reference) - wins - losses} | {sign_test_p(wins, losses):.1e} |")


if __name__ == "__main__":
    main()
