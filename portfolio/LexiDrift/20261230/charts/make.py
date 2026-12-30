"""Makes ml_results.embedded.html: the charts on the model, in one file that needs no internet.

    python make.py             put ml_results.json into ml_results.html
    python make.py --measure   first measure again: runs the model on the test (needs ML/requirements.txt and the checkpoints)
"""

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PAGE, DATA, OUT = HERE / "ml_results.html", HERE / "ml_results.json", HERE / "ml_results.embedded.html"
MARKER = "<!-- VISUAL_ANALYTICS_EMBEDDED_DATA -->"

FIXED, WRONG, LEFT = "Fixed", "Changed to a wrong word", "Left alone"


def outcome(e, after: str) -> str:
    return FIXED if after == e.right else LEFT if after == e.typed else WRONG


def area(positive, negative) -> float:
    """How often a mistake scores higher than a right word. A tie counts half."""
    import numpy as np

    ordered = np.sort(negative)
    below, upto = np.searchsorted(ordered, positive, "left"), np.searchsorted(ordered, positive, "right")
    return float(((below + upto) / 2).sum() / (len(positive) * len(negative)))


def curve(scores, wrong) -> list[list[int]]:
    """Right words falsely marked and mistakes caught, for every limit. Only the corners are kept."""
    import numpy as np

    order = np.argsort(-scores, kind="stable")
    ends = np.append(np.flatnonzero(np.diff(scores[order])), len(scores) - 1)
    caught, false = np.cumsum(wrong[order])[ends], np.cumsum(~wrong[order])[ends]
    points = [[0, 0], *([int(f), int(c)] for f, c in zip(false, caught, strict=True))]
    kept = points[:1]
    for before, here, after in zip(points, points[1:], points[2:], strict=False):
        if (here[0] - before[0]) * (after[1] - here[1]) != (here[1] - before[1]) * (after[0] - here[0]):
            kept.append(here)
    return [*kept, points[-1]]


def roc(name: str, margins: dict, wrong, sentence, only) -> dict:
    """With the range from drawing the test sentences again 1,000 times: six people typed each of them."""
    import numpy as np

    rng, wrong, sentence = np.random.default_rng(1), wrong[only], sentence[only]
    places = [np.flatnonzero(sentence == s) for s in np.unique(sentence)]
    draws = [np.concatenate([places[i] for i in rng.integers(len(places), size=len(places))]) for _ in range(1000)]
    series = []
    for label, all_scores in margins.items():
        scores = all_scores[only]
        again = [area(scores[d][wrong[d]], scores[d][~wrong[d]]) for d in draws]
        low, high = np.percentile(again, [2.5, 97.5])
        series.append({"name": label, "auc": round(area(scores[wrong], scores[~wrong]), 4),
                       "low": round(float(low), 3), "high": round(float(high), 3), "points": curve(scores, wrong)})  # fmt: skip
    return {"name": name, "mistakes": int(wrong.sum()), "right": int((~wrong).sum()), "series": series}


def times() -> list[dict]:
    """The middle, 95 of 100 and slowest times, from the page on benchmarks."""
    text = (ROOT / "docs/systems/benchmarks.md").read_text("utf-8")
    found = re.findall(r"(?m)^\| \**([^|*]+?)\** \| \**([\d.]+) ms\** \| \**([\d.]+) ms\** \| \**([\d.]+) ms\** \|$", text)
    if len(found) != 4:
        sys.exit("The table in docs/systems/benchmarks.md has changed.")
    return [{"name": n, "middle": float(a), "most": float(b), "slowest": float(c)} for n, a, b, c in found]


def measure() -> dict:
    sys.path.insert(0, str(ROOT / "ML"))
    sys.dont_write_bytecode = True
    import numpy as np
    import torch
    from lexidrift_ml import fair, places
    from lexidrift_ml.data import bare, examples, rare_unused, rows, sentences
    from lexidrift_ml.deploy import opened, tested, today
    from lexidrift_ml.evaluate import Gate, decide, nearest, nearest_gate, score
    from lexidrift_ml.model import load
    from lexidrift_ml.train import checking

    model, gate, about = opened(places.RELEASED)
    rank, lang = model.words.rank, about["lang"]
    test = [r for r in rows(lang) if r["part"] == "test"]
    asked = [(r["person"], r["meant"], e) for r in test for e in examples([r], after=0)]
    decided = decide(model, [e for _, _, e in asked])

    # The two halves of each score, apart.
    halves, parts = [], []
    model.slips.register_forward_hook(lambda _, __, out: halves.append(out.squeeze(-1)))
    with torch.no_grad():
        for start in range(0, len(asked), 512):
            both = model.score([e for _, _, e in asked[start : start + 512]])
            parts += list(zip(both.tolist(), halves[-1].tolist(), strict=True))

    def margin(e, scores):
        others = scores[1 : len(e.choices)]
        return (max(others) if others else -1e4) - scores[0]

    whole, sentence, slip, details = [], [], [], []
    for (_, _, e), (both, slips) in zip(asked, parts, strict=True):
        fits = [b - s for b, s in zip(both, slips, strict=True)]
        whole.append(margin(e, both))
        sentence.append(margin(e, fits))
        slip.append(margin(e, slips))
        details.append((both, fits, slips))
    wrong = np.array([e.typed != e.right for _, _, e in asked])
    real = np.array([e.typed in rank for _, _, e in asked])
    where = np.unique([m for _, m, _ in asked], return_inverse=True)[1]
    margins = {"Whole score": np.array(whole), "Sentence only": np.array(sentence), "Slip only": np.array(slip)}

    flows, people, picked = {}, {}, {}
    for i, ((person, _, e), (_, word, better)) in enumerate(zip(asked, decided, strict=True)):
        if e.typed == e.right:
            continue
        end = outcome(e, word if gate.lets(e, word, better, model.words) else e.typed)
        kind = "Another real word" if e.typed in rank else "Not a word"
        first = "Right word first" if word == e.right else "Other word first" if e.right in e.choices else "Not in its 12"
        flows[kind, first, end] = flows.get((kind, first, end), 0) + 1
        people.setdefault(person, dict.fromkeys((FIXED, WRONG, LEFT), 0))[end] += 1
        picked.setdefault((kind, first, end), []).append(i)

    # Examples for the last chart: spread evenly over each way it can end, not picked by hand.
    shown = []
    for (kind, first, end), places_ in sorted(picked.items(), key=lambda x: (x[0][2], -len(x[1]))):
        wanted = 4 if end == FIXED else 3 if end == WRONG else 2
        places_ = list({(asked[i][2].before, asked[i][2].typed): i for i in places_}.values())
        for i in sorted({places_[len(places_) * (2 * k + 1) // (2 * wanted)] for k in range(wanted)}):
            (_, _, e), (both, fits, slips) = asked[i], details[i]
            shown.append({"before": e.before, "typed": e.typed, "right": e.right, "end": end, "real": e.typed in rank,
                          "words": [{"word": w, "all": round(both[n] - both[0], 2), "sentence": round(fits[n] - fits[0], 2),
                                     "slip": round(slips[n] - slips[0], 2)} for n, w in enumerate(e.choices)]})  # fmt: skip

    strange = [d for d in decided if d[0].typed not in rank]
    limits = []
    for limit in sorted({*(round(x * 0.1, 1) for x in range(0, 121)), round(gate.not_a_word, 4)}):
        changed = [(e, w) for e, w, better in strange if better > (gate.not_a_word if limit == round(gate.not_a_word, 4) else limit)]
        limits.append({"limit": limit, "fixed": sum(e.typed != e.right == w for e, w in changed),
                       "wrong": sum(e.typed != e.right != w for e, w in changed),
                       "spoiled": sum(e.typed == e.right for e, _ in changed)})  # fmt: skip

    recipe, steps = places.recipe(about["recipe"]), []
    check = [e for e in checking(recipe) if e.typed != e.right]
    for step in range(recipe["train"]["save_every"], recipe["train"]["steps"] + 1, recipe["train"]["save_every"]):
        weights = places.CHECKPOINTS / recipe["name"] / f"step-{step}.safetensors"
        older = load(recipe, places.RELEASED, weights)
        found = [(e.typed in rank, w == e.right) for e, w, _ in decide(older, check)]
        steps.append({"step": step} | {name: [sum(hit for r, hit in found if r == is_real), sum(r == is_real for r, _ in found)]
                                       for name, is_real in (("Not a word", False), ("Another real word", True))})  # fmt: skip

    # The simple fixer without machine learning. "Always on" takes the closest word however far it is.
    simple, careful = nearest(model, [e for _, _, e in asked]), nearest_gate(model, recipe["gate"], lang)
    fixers = {"Model": (decided, gate), "Simple fixer, careful": (simple, careful),
              "Simple fixer, always on": (simple, Gate(-1e9, float("inf")))}  # fmt: skip
    unknown = rare_unused(model.words)
    left = {"Model": decide(model, unknown), "Simple": nearest(model, unknown)}

    def ends_of(which, only) -> dict:
        d, g = fixers[which]
        found = dict.fromkeys((FIXED, WRONG, LEFT), 0)
        for (person, _, _), (e, word, better) in zip(asked, d, strict=True):
            if e.typed != e.right and only(person, e):
                found[outcome(e, word if g.lets(e, word, better, model.words) else e.typed)] += 1
        return found

    def changed(which, limit) -> int:
        return sum(better > limit for *_, better in left[which])

    before = [(r["person"], e) for r in rows(lang) if r["part"] == "learn" for e in examples([r], after=0) if e.typed != e.right]
    made = {(p, e.typed, e.right) for p, e in before}
    learned = {bare(w) for s in sentences(lang)[0] for w in s.split()}
    groups = {"A mistake this person never made before": lambda p, e: (p, e.typed, e.right) not in made,
              "A word that is not in the training sentences": lambda _, e: e.right not in learned}  # fmt: skip
    pairs = [(p, e.typed, e.right) for p, e in before if e.typed in rank]
    own = {p: frozenset((t, r) for q, t, r in pairs if q == p and pairs.count((p, t, r)) >= 2) for p in people}
    known = [score(model, [d for (q, _, _), d in zip(asked, decided, strict=True) if q == p], gate, own[p]) for p in people]

    # Typos of real people. Only the practice part: the locked one is for one final test.
    typos = fair.compare(fair.fast(model))
    kinds = ("real mistakes", "of these, not a word", "of these, another real word", "words kept out of training")
    typos = {"documents": typos["documents"], "ways": [
        {"name": way, "right": found["right words"], "groups": [
            {"name": g, FIXED: found[g]["fixed"], WRONG: found[g]["wrong"],
             LEFT: found[g]["of"] - found[g]["fixed"] - found[g]["wrong"]} for g in kinds]}
        for way, found in typos["ways"].items()]}  # fmt: skip

    score_, habits = tested(model, gate, lang), today(lang)
    ends = {end: sum(n for key, n in flows.items() if key[2] == end) for end in (FIXED, WRONG, LEFT)}
    if (ends[FIXED], ends[WRONG], sum(ends.values())) != (score_.fixed, score_.wrong, score_.mistakes):
        sys.exit("The parts do not add up to the test result.")
    if any(about["test"][k] != v for k, v in score_.dict().items()):
        sys.exit("The result is not the one in ML/model/released/model.toml.")
    return {
        "tested": about["made"], "typos": typos,
        "gate": round(gate.not_a_word, 4),
        "mistakes": score_.mistakes, "right_words": score_.right_words, "unknown": len(unknown), "sentences": len({r["meant"] for r in test}),
        "strange_right": sum(e.typed == e.right for e, _, _ in strange),
        "outcomes": [
            {"name": "Habits", FIXED: habits.fixed, WRONG: 0, LEFT: habits.mistakes - habits.fixed, "spoiled": habits.spoiled},
            {"name": "Model", **ends, "spoiled": score_.spoiled, "changed": changed("Model", gate.not_a_word)},
            *({"name": n, **ends_of(n, lambda *_: True), "spoiled": score(model, simple, fixers[n][1]).spoiled,
               "changed": changed("Simple", fixers[n][1].not_a_word)} for n in ("Simple fixer, careful", "Simple fixer, always on")),
        ],
        "careful": round(-careful.not_a_word, 2),
        "known": {"fixed": sum(k.fixed for k in known), "wrong": sum(k.wrong for k in known), "spoiled": sum(k.spoiled for k in known)},
        "new": [{"name": g, "who": w, **ends_of(w, only)} for g, only in groups.items() for w in ("Model", "Simple fixer, careful")],
        "flows": [{"path": list(k), "count": n} for k, n in sorted(flows.items())],
        "roc": [roc("All words", margins, wrong, where, np.ones(len(wrong), bool)),
                roc("Real words only", margins, wrong, where, real)],
        "limits": limits, "people": people, "steps": steps, "examples": shown, "times": times(), "waits": 40,
    }  # fmt: skip


def main() -> None:
    options = argparse.ArgumentParser(description="Makes the page with charts.")
    options.add_argument("--measure", action="store_true", help="run the model on the test again")
    if options.parse_args().measure:
        DATA.write_text(json.dumps(measure(), indent=1, ensure_ascii=False) + "\n", "utf-8", newline="\n")
        print(f"Wrote {DATA}")
    page, data = PAGE.read_text("utf-8"), json.loads(DATA.read_text("utf-8"))
    if page.count(MARKER) != 1:
        sys.exit(f"{PAGE.name} needs {MARKER} once.")
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    block = f'<script id="visual-analytics-embedded-data" type="application/json">{packed}</script>'
    OUT.write_text(page.replace(MARKER, block), "utf-8", newline="\n")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
