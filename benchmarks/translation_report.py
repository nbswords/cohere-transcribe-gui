# coding:utf-8
"""Print the tables of benchmarks/translation.md from the JSON that translate.py writes.

usage: python benchmarks/translation_report.py <flores_plus_devtest_dir> <results.json>
"""

import json
import math
import os
import sys
from collections import defaultdict
from statistics import mean

import sacrebleu

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from translate import load_flores  # noqa: E402

# A sentence-by-sentence gap with a sign-test p at or above this is marked as not significant.
SIGNIFICANT_P = 0.05


def main():
    folder, results_path = sys.argv[1], sys.argv[2]
    with open(results_path, encoding="utf-8") as results_file:
        results = json.load(results_file)
    models = list(dict.fromkeys(result["model"] for result in results))
    by_pair = defaultdict(dict)
    for result in results:
        by_pair[result["pair"]][result["model"]] = result
    comparisons = {pair: compare_with_best(folder, pair, pair_results) for pair, pair_results in by_pair.items()}
    print_chrf_summary(by_pair, models)
    print_model_summary(by_pair, models, comparisons)
    print_best_by_target(by_pair, models)
    for pair, pair_results in by_pair.items():
        print_pair_details(pair, pair_results, comparisons[pair])


def compare_with_best(folder, pair, pair_results):
    """The pair's highest-chrF result, and (other result, wins, losses, p) for every other model."""
    results = sorted(pair_results.values(), key=lambda result: result["chrf"], reverse=True)
    reference = load_flores(folder, pair.split(":")[1], len(results[0]["output"]))
    best_scores = sentence_scores(results[0], reference)
    rows = []
    for other in results[1:]:
        other_scores = sentence_scores(other, reference)
        wins = sum(b > o for b, o in zip(best_scores, other_scores))
        losses = sum(b < o for b, o in zip(best_scores, other_scores))
        rows.append((other, wins, losses, sign_test_p(wins, losses)))
    return results[0], rows


def print_chrf_summary(by_pair, models):
    count = len(next(iter(next(iter(by_pair.values())).values()))["output"])
    print(f"## chrF by language pair ({count} sentences each)\n")
    print("| Pair | " + " | ".join(models) + " | Highest |")
    print("| --- |" + " --- |" * (len(models) + 1))
    for pair, pair_results in by_pair.items():
        best = max(pair_results.values(), key=lambda result: result["chrf"])
        cells = [str(pair_results[model]["chrf"]) if model in pair_results else "–" for model in models]
        print(f"| {arrow(pair)} | " + " | ".join(cells) + f" | {best['model']} |")
    print("| Mean | " + " | ".join(f"{mean(r[m]['chrf'] for r in by_pair.values() if m in r):.1f}" for m in models)
          + " | |")


def print_model_summary(by_pair, models, comparisons):
    print(f"\n## Each model over all {len(by_pair)} pairs\n")
    print("| Model | Highest chrF | Highest and ahead of every other model (p < 0.05) | "
          "Behind the highest model (p < 0.05) | Lines left untranslated | Misnumbered batches | Minutes |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for model in models:
        highest = [pair for pair, (best, _) in comparisons.items() if best["model"] == model]
        clearly_ahead = [pair for pair in highest if all(p < SIGNIFICANT_P for *_, p in comparisons[pair][1])]
        behind = sum(other["model"] == model and p < SIGNIFICANT_P
                     for _, rows in comparisons.values() for other, _, _, p in rows)
        untranslated = sum(by_pair[pair][model]["untranslated"] for pair in by_pair if model in by_pair[pair])
        batches = [by_pair[pair][model]["misnumbered_batches"].split("/") for pair in by_pair if model in by_pair[pair]]
        misnumbered = f"{sum(int(bad) for bad, _ in batches)}/{sum(int(total) for _, total in batches)}"
        minutes = sum(by_pair[pair][model]["seconds"] for pair in by_pair if model in by_pair[pair]) / 60
        print(f"| {model} | {len(highest)} | {len(clearly_ahead)} | {behind} | {untranslated} | {misnumbered} | "
              f"{minutes:.0f} |")


def print_best_by_target(by_pair, models):
    print("\n## Highest mean chrF for each target language\n")
    print("| Target | Pairs | Highest mean chrF | Next | Pairs it scored highest |")
    print("| --- | --- | --- | --- | --- |")
    targets = defaultdict(list)
    for pair in by_pair:
        targets[pair.split(":")[1]].append(pair)
    for target, pairs in targets.items():
        means = {model: mean(by_pair[pair][model]["chrf"] for pair in pairs)
                 for model in models if all(model in by_pair[pair] for pair in pairs)}
        ranked = sorted(means, key=means.get, reverse=True)
        first = ranked[0]
        runner_up = f"{ranked[1]} ({means[ranked[1]]:.1f})" if len(ranked) > 1 else "–"
        won = sum(max(by_pair[pair].values(), key=lambda result: result["chrf"])["model"] == first for pair in pairs)
        print(f"| {target} | {len(pairs)} | {first} ({means[first]:.1f}) | {runner_up} | {won} of {len(pairs)} |")


def print_pair_details(pair, pair_results, comparison):
    results = list(pair_results.values())
    print(f"\n## {arrow(pair)}\n")
    print("| Model | chrF | Lines left untranslated | Characters in the other Chinese script | Misnumbered batches | Seconds |")
    print("| --- | --- | --- | --- | --- | --- |")
    for result in sorted(results, key=lambda result: result["chrf"], reverse=True):
        share = result["wrong_script_share"]
        script = "–" if share is None else f"{100 * share:.1f}%"
        print(f"| {result['model']} | {result['chrf']} | {result['untranslated']} | {script} | "
              f"{result['misnumbered_batches']} | {result['seconds']} |")
    best, rows = comparison
    count = len(best["output"])
    print(f"\n{best['model']} against each other model, sentence by sentence:\n")
    print(f"| Other model | {best['model']} higher | Lower | Equal | Sign test p |")
    print("| --- | --- | --- | --- | --- |")
    for other, wins, losses, p in rows:
        print(f"| {other['model']} | {wins} | {losses} | {count - wins - losses} | {p:.1e}"
              f"{'' if p < SIGNIFICANT_P else ' (not significant)'} |")


def sentence_scores(result, reference):
    return [sacrebleu.sentence_chrf(line, [ref]).score for line, ref in zip(result["output"], reference)]


def sign_test_p(wins, losses):
    """Two-sided exact sign test: how likely a split at least this uneven is by chance."""
    n, k = wins + losses, min(wins, losses)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def arrow(pair):
    source_language, target_language = pair.split(":")
    return f"{source_language} → {target_language}"


if __name__ == "__main__":
    main()
