"""Makes ml_round2.embedded.html: the charts on round 2 of the model, in one file that needs no internet.

    python make.py             put ml_round2.json into ml_round2.html
    python make.py --measure   first measure again on the practice texts (needs ML/requirements.txt, the texts and the checkpoints)
    python make.py --tries F   first read the scores of every save from folder F. For each recipe in TRIES, made with:
                               python ML/lexi.py --recipe RECIPE fair --all > F/all-RECIPE.txt

The two locked tests are never run from here. Their numbers come from the saved runs, ML/texts/fair-runs.jsonl.txt and proof-runs.jsonl.txt.
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ROUND1 = HERE.parents[1] / "20261230" / "charts"
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("round1", ROUND1 / "make.py")
round1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(round1)
sys.path.insert(0, str(ROOT / "ML"))

FIXED, WRONG, LEFT = round1.FIXED, round1.WRONG, round1.LEFT
GOOD, BAD = "Suggested the right word", "Suggested a wrong word"
TRIES = {"Try 1: more text": "bert-tiny-tatoeba", "Try 2: real slips": "bert-tiny-tatoeba-2", "Try 3: bigger model": "bert-mini-tatoeba"}
OLD = ("bert-tiny", 4000)  # the model of round 1
TRUST, CLOSE = 0.2, -2.883  # the simple rule, as in the app: crates/lexidrift-model/src/typos.rs


def tries(folder: Path) -> dict:
    """Every save of the three trainings on the practice part, together with the simple rule."""
    line = re.compile(r"(?m)^step-(\d+): fixed (\d+) of (\d+), wrong word (\d+), real words fixed (\d+);.*right words changed (\d+)$")
    found = []
    for name, recipe in TRIES.items():
        rows = [[int(x) for x in row] for row in line.findall((folder / f"all-{recipe}.txt").read_text("utf-8"))]
        steps = {int(p.stem.split("-")[1]) for p in (ROOT / "ML/model/checkpoints" / recipe).glob("step-*.safetensors")}
        if steps != {row[0] for row in rows}:
            sys.exit(f"Not every save of {recipe} was scored.")
        found.append({"name": name, "saves": [dict(zip(("step", "fixed", "of", "wrong", "real words", "spoiled"), row, strict=True)) for row in rows]})
    return {"tries": found}


def practice() -> dict:
    """All ways on the practice part, with the model that is in the app."""
    from lexidrift_ml import fair, places
    from lexidrift_ml.deploy import opened

    return fair.compare(fair.fast(opened(places.RELEASED)[0]))


def groups(result: dict, way: str) -> list[dict]:
    names = ("of these, not a word", "of these, another real word", "words kept out of training")
    found = [result["ways"][way][n] for n in names]
    return [{"name": n, FIXED: f["fixed"], WRONG: f["wrong"], LEFT: f["of"] - f["fixed"] - f["wrong"], "of": f["of"],
             "more": f.get("more in 100"), "range": f.get("range")} for n, f in zip(names, found, strict=True)]  # fmt: skip


def inside() -> dict:
    """What the scores of both models say on the practice part, and what the app does with them."""
    import numpy as np
    from lexidrift_ml import fair, places, proof
    from lexidrift_ml.data import examples, rows
    from lexidrift_ml.deploy import opened
    from lexidrift_ml.download import base
    from lexidrift_ml.model import load

    model, gate, about = opened(places.RELEASED)
    model, words = fair.fast(model), model.words
    recipe = places.recipe(OLD[0])
    old = fair.fast(load(recipe, base(recipe), places.CHECKPOINTS / OLD[0] / f"step-{OLD[1]}.safetensors"))
    cases = [c for c in fair.test(fair.PRACTICE, words) if c.kind == "real"]
    for c in cases:
        c.choices = words.candidates(c.typed, model.most)
    alone = {"Round 1 model": fair.asked(old, cases), "Round 2 model": fair.asked(model, cases)}
    wrong = np.array([c.typed != c.right for c in cases])
    known = np.array([c.known for c in cases])
    where = np.unique([c.document for c in cases], return_inverse=True)[1]
    margins = {n: np.array([g.max() if len(g) else -1e4 for g in given]) for n, given in alone.items()}

    # What the app does with ML on, for someone without a past: both together for what is no word, the model alone for real words.
    def together(typed, choices, far, better):
        """Which word, and whether the app changes it. What the model holds back is only suggested."""
        both = far + proof.HALF * better
        if both.max() > proof.TOGETHER:
            return choices[1 + int(both.argmax())], True
        return (choices[1 + int(far.argmax())], False) if far.max() > CLOSE else (None, False)

    rule, flows, suggested = fair.simple(cases, words, TRUST), {}, []
    for c, r, m in zip(cases, rule, alone["Round 2 model"], strict=True):
        who, word, change = "Nobody", None, False
        if not c.known and len(r):
            word, change = together(c.typed, c.choices, r, m)
            who = "Rule and ML together" if word else who
        elif c.known and len(m):
            best, better = c.choices[1 + int(m.argmax())], float(m.max())
            suggested.append((better, c.typed != c.right, best == c.right and c.typed != c.right))
            if better > gate.suggest:
                who, word = "ML", best
        if c.typed != c.right:
            right = word == c.right
            end = LEFT if word is None else (FIXED if right else WRONG) if change else (GOOD if right else BAD)
            key = ("Another real word" if c.known else "Not a word", who, end)
            flows[key] = flows.get(key, 0) + 1

    limits = []
    for limit in sorted({*(round(2 + x * 0.1, 1) for x in range(81)), gate.suggest}):
        shown = [(real, right) for better, real, right in suggested if better > limit]
        limits.append({"limit": limit, "right": sum(r for _, r in shown), "other": sum(m and not r for m, r in shown),
                       "needless": sum(not m for m, _ in shown)})  # fmt: skip

    # One decision, on our own made-up typing: spread evenly over each way it can end, not picked by hand.
    halves, asked = [], []
    model.slips.register_forward_hook(lambda _, __, out: halves.append(out.squeeze(-1)))
    asked = examples([r for r in rows("en") if r["part"] == "test"], after=0)
    picked, seen = {}, set()
    from lexidrift_ml.evaluate import decide

    for e, best, better in decide(model, asked):
        real, change = e.typed in words.rank, False
        if (e.typed == e.right and not (real and better > gate.suggest)) or (e.before, e.typed) in seen or len(e.choices) < 2:
            continue
        seen.add((e.before, e.typed))
        word = best if better > gate.suggest else None
        if not real:
            word, change = together(e.typed, e.choices, fair.close([e], words, TRUST)[0], fair.asked(model, [fair.Case(e.before, e.typed, e.right, choices=e.choices)])[0])
        right = word == e.right
        end = LEFT if word is None else (FIXED if right else WRONG) if change else (GOOD if right else BAD)
        picked.setdefault(end, []).append((e, real))
    import torch

    shown = []
    for end in (GOOD, BAD, FIXED, WRONG, LEFT):
        found, wanted = picked.get(end, []), {GOOD: 5, FIXED: 4}.get(end, 3)
        for i in sorted({len(found) * (2 * k + 1) // (2 * wanted) for k in range(wanted)} if found else ()):
            e, real = found[i]
            halves.clear()
            with torch.no_grad():
                both = model.score([e])[0].tolist()
            slip = halves[-1].reshape(-1).tolist()
            part, far = (1, [0] * len(e.choices)) if real else (proof.HALF, [0, *fair.close([e], words, TRUST)[0].tolist()])
            over = gate.suggest if real else proof.TOGETHER
            shown.append({"before": e.before, "typed": e.typed, "right": e.right, "end": end, "real": real, "words": [
                {"word": w, "all": round(part * (both[n] - both[0]) + far[n] - over, 2), "slip": round(part * (slip[n] - slip[0]), 2),
                 "sentence": round(part * (both[n] - both[0] - slip[n] + slip[0]), 2), "near": round(far[n], 2)}
                for n, w in enumerate(e.choices) if n]})  # fmt: skip
    return {
        "kept": proof.compare(model, [c for c in fair.test(fair.PRACTICE, words) if c.kind != "real"])["ways"],
        "roc": [round1.roc("What was typed is not a word", margins, wrong, where, ~known),
                round1.roc("It is another real word", margins, wrong, where, known)],
        "flows": [{"path": list(k), "count": n} for k, n in sorted(flows.items())],
        "gate": proof.TOGETHER, "suggest": gate.suggest, "limits": limits, "words": int(known.sum()),
        "real_mistakes": int((known & wrong).sum()), "examples": shown, "made_up": about["test"], "tested": about["made"],
    }  # fmt: skip


def measure() -> dict:
    found, compared = inside(), practice()
    locked = json.loads((ROOT / "ML/texts/fair-runs.jsonl.txt").read_text("utf-8").splitlines()[-1])
    first = json.loads((ROUND1 / "ml_results.json").read_text("utf-8"))
    before = {w["name"]: w["groups"] for w in first["typos"]["ways"]}
    made_up = {o["name"]: o for o in first["outcomes"]}
    pick = lambda g: {k: g[k] for k in (FIXED, WRONG, LEFT)}
    test, new = found.pop("made_up"), groups(compared, "with the model")
    simple = groups(compared, "simple fixer")
    if [pick(g) for g in simple] != [pick(g) for g in before["simple fixer"][1:]]:
        sys.exit("The simple rule gives other numbers than in round 1, so the two cannot be compared.")
    rounds = [{"name": "Our made-up test", "Simple rule": pick(made_up["Simple fixer, careful"]), "Round 1": pick(made_up["Model"]),
               "Round 2": {FIXED: test["fixed"], WRONG: test["wrong"], LEFT: test["mistakes"] - test["fixed"] - test["wrong"]}}]  # fmt: skip
    for i, name in enumerate(("Real typos: not a word", "Real typos: another real word", "Words kept out of training")):
        rounds.append({"name": name, "Simple rule": pick(simple[i]), "Round 1": pick(before["with the model"][i + 1]), "Round 2": pick(new[i])})
    del rounds[-1]["Round 1"]  # its model saw these words in training, as single words. Only round 2 kept them out
    ways = {"Simple rule": "simple fixer", "+ our model": "with the model", "Model alone": "the model alone"}
    total = lambda r: {k: r["ways"]["with the model"]["real mistakes"][k] for k in ("more in 100", "range", "of")}
    proven = json.loads((ROOT / "ML/texts/proof-runs.jsonl.txt").read_text("utf-8").splitlines()[-1])
    return found | {
        "proof": proven,
        "rounds": rounds,
        "locked": {"documents": locked["documents"], "ways": [
            {"name": n, "groups": groups(locked, w), "right": locked["ways"][w]["right words"]} for n, w in ways.items()]},
        "gains": [{"part": p, "all": total(r), "groups": groups(r, "with the model")} for p, r in (("Practice", compared), ("Locked", locked))],
        "simple": compared["ways"]["simple fixer"]["real mistakes"],
        "practice_right": compared["ways"]["with the model"]["right words"],
        "times": {"Round 1": first["times"], "Round 2": round1.times()},
        "waits": 40,
    }  # fmt: skip


def main() -> None:
    options = argparse.ArgumentParser(description="Makes the page with charts.")
    options.add_argument("--measure", action="store_true", help="run the models on the practice texts again")
    options.add_argument("--tries", type=Path, metavar="FOLDER", help="read the scores of every save")
    asked, data = options.parse_args(), HERE / "ml_round2.json"
    kept = json.loads(data.read_text("utf-8")) if data.exists() else {}
    new = (measure() if asked.measure else {}) | (tries(asked.tries) if asked.tries else {})
    if new:
        data.write_text(json.dumps(kept | new, indent=1, ensure_ascii=False) + "\n", "utf-8", newline="\n")
        print(f"Wrote {data}")
    round1.PAGE, round1.DATA, round1.OUT = HERE / "ml_round2.html", data, HERE / "ml_round2.embedded.html"
    if round1.PAGE.exists():
        sys.argv = sys.argv[:1]
        round1.main()


if __name__ == "__main__":
    main()
