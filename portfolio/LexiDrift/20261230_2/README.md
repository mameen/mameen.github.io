# Slides, 2026-12-30: the model, round 2

The next step after [round 1](../20261230/README.md), which stays as it was: more training text, a locked test on real typos, and what that changed in the app. The
slides are `ml_round2.pdf`. To change them, edit the words in `ml_round2.html`, then run:

```powershell
python make.py --preview
```

`make.py` uses the script of [the first slides](../20261229/README.md). `_preview.png` shows all slides in one picture; git ignores it.
`options.png` is cut out of [the how-to picture](../../howto/images/keyboard.png) of that day.

| Slides | Where the facts come from |
|---|---|
| Practice and locked test | [Mistakes of real people](../../../ML/README.md#on-mistakes-of-real-people), `JOURNAL.md`, and `ML/texts/fair-runs.jsonl.txt` |
| Suggestions | [The gate](../../systems/model.md#5-the-gate) |
| The simple rule | [Common typos](../../systems/correction.md#common-typos) |
| Size and times | [The model](../../systems/model.md), [Benchmarks](../../systems/benchmarks.md) |
| Datasets | [Texts of others](../../../ML/texts/README.md) |

The `then` and `than` example is tested in `crates/lexidrift-model/src/lib.rs`.
