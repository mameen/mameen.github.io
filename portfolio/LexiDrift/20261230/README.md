# Slides, 2026-12-30: the model

Slides on why LexiDrift tries a small ML model, how it learns, and what came out: `ml.pdf`. To change them, edit the
words in `ml.html`, then run:

```powershell
python make.py --preview
```

`make.py` uses the script and the look of [the first slides](../20261229/README.md). `_preview.png` shows all slides in one
picture; git ignores it.

| Slides | Where the facts come from |
|---|---|
| Shape and score | [The model](../../systems/model.md) |
| Training data and RLHF | [How the model learns](../../systems/model-training.md) |
| Times | [Benchmarks](../../systems/benchmarks.md) |
| Outcome | [Results](../../../ML/README.md#results) |
| Datasets | [Texts of others](../../../ML/texts/README.md) |

The `form` and `from` examples are tested in `crates/lexidrift-model/src/lib.rs`. The numbers on the model are those of 2026-12-29. After
new training, change them here too.

Corrected on 2026-12-30: the first version compared the model only with habits, and called it 3.5 times as good. A simple fixer without
ML fixes more in the same test.

This is round 1, and stays as it was. What came next: [round 2](../20261230_2/README.md).

## Charts

[charts/ml_results.embedded.html](charts/ml_results.embedded.html) is an interactive page with ten charts on the same model. It is
one file that loads nothing, so it opens with a double click. GitHub shows only its code: download it first, or put it on a web page.

| File in `charts` | What it is |
|---|---|
| `ml_results.html` | The page, without numbers. Change words and charts here |
| `ml_results.json` | The numbers. Made by `make.py --measure`, never by hand |
| `ml_results.embedded.html` | Both together. Made by `make.py` |

```powershell
python charts/make.py
```

`--measure` runs the model on both tests again, in under two minutes. It needs the texts from
`python ML/lexi.py texts`, what [ML](../../../ML/README.md) needs, and the checkpoints from training. It stops when the result is not the one in `ML/model/released/model.toml`. The times come from
[Benchmarks](../../systems/benchmarks.md).
