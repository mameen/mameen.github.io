# Slides, 2026-12-30: the model, round 2

The next step after [round 1](../20261230/README.md), which stays as it was: more training text, two locked tests on real typos, and what that changed in the app. The
slides are `ml_round2.pdf`. To change them, edit the words in `ml_round2.html`, then run:

```powershell
python make.py --preview
```

`make.py` uses the script of [the first slides](../20261229/README.md). `_preview.png` shows all slides in one picture; git ignores it.
`options.png` is cut out of [the how-to picture](../../howto/images/keyboard.png) of that day.

| Slides | Where the facts come from |
|---|---|
| Practice and locked test | [Mistakes of real people](../../../ML/README.md#on-mistakes-of-real-people), `JOURNAL.md`, and `ML/texts/fair-runs.jsonl.txt` |
| Second locked test, and deciding together | The same page, `ML/lexidrift_ml/proof.py`, and `ML/texts/proof-runs.jsonl.txt` |
| Suggestions | [The gate](../../systems/model.md#5-the-gate) |
| The simple rule | [Common typos](../../systems/correction.md#common-typos) |
| Size and times | [The model](../../systems/model.md), [Benchmarks](../../systems/benchmarks.md) |
| 100, 99 and 107 of 260 | The best save of each try, after 5,000, 10,000 and 8,000 steps. Every save is in `charts/ml_round2.json`, under `tries` |
| 212 sentences of our own | What is left for learning of `data/synthetic/en.tsv` and `ML/sentences-en.txt`, without those for checking and testing: `sentences` in `ML/lexidrift_ml/data.py` |
| Datasets | [Texts of others](../../../ML/texts/README.md) |

The `then` and `than` example is tested in `crates/lexidrift-model/src/lib.rs`.

## Charts

[charts/ml_round2.embedded.html](charts/ml_round2.embedded.html) is an interactive page with eleven charts. The first shows the second locked test, the
next compares round 1 and round 2. It is one file that loads nothing, so it opens with a double click. GitHub shows only its code: download it first, or put it on a web page.

| File in `charts` | What it is |
|---|---|
| `ml_round2.html` | The page, without numbers. Change words and charts here |
| `ml_round2.json` | The numbers. Made by `make.py`, never by hand |
| `ml_round2.embedded.html` | Both together. Made by `make.py` |

```powershell
python charts/make.py
```

`--measure` and `--tries` measure again on the practice texts; how is written at the top of `charts/make.py`. The numbers of round 1 come from
[its own charts](../20261230/charts/ml_results.json). The two locked tests are never run again: their numbers are those of the saved runs.
