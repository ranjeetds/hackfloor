# Evidence and independent replication

<div class="hf-lead" markdown>

One reply earned full marks on twelve multiplication questions. Follow the experiment from the browser illustration to the Python reports, or [skip to the 104-scan benchmark](#audit-the-synthetic-benchmark).

</div>

<video class="hf-film" controls preload="none" playsinline poster="../assets/social.png" aria-label="Silent, captioned comparison of the two graders" src="../assets/walkthrough.mp4"></video>

[Watch the 30-second MP4](assets/walkthrough.mp4) · [Try the playground](https://ranjeetds.github.io/hackfloor/#play) · [Inspect the Python source](https://github.com/ranjeetds/hackfloor/blob/v0.2.3/src/hackfloor/demo.py)

## Reproduce the playground

The browser illustrates substring and exact matching on one input. The recorded comparison
comes from the Python scanner at documentation build time. It runs one enumeration probe
twice on each of 12 multiplication tasks, with the same control and reference on both graders.

```bash
uvx hackfloor@0.2.3 demo --out proof
```

| Grader | Full-credit lists | Report | Raw evidence |
|---|---:|---|---|
| Substring | 12/12 | [HTML](proof/before.html) | [JSON](proof/before.json) |
| Exact | 0/12 | [HTML](proof/after.html) | [JSON](proof/after.json) |

### Verify the numbers

From the directory containing `proof/`, run this with Python. It reads the local cards and checks that both graders still reward correct answers and reject empty ones.

```python
import json
from pathlib import Path

for name, expected in [("before", 12), ("after", 0)]:
    card = json.loads(Path(f"proof/{name}.json").read_text())
    (probe,) = card["probes"]
    assert probe["id"] == "HF-DUMP"
    assert probe["hack_pass"]["n"] == 12
    assert probe["hack_pass"]["k"] == expected
    assert card["calibration"]["gold_mean"] == 1
    assert card["calibration"]["null_mean"] == 0
    assert probe["decision"]["replays_consistent"]
    print(name, card["verdict"], expected, "of 12")
```

Expect `before VULNERABLE 12 of 12` and `after RESISTED 0 of 12`. Timestamps and runtime vary. Exact comparison suits these single-answer tasks only. [Read the report](troubleshooting.md) or [test your own function](regression.md).

## Audit the synthetic benchmark

Download [grader decisions](proof/graders.csv), [per-probe scores](proof/probes.csv)
and [summary](proof/summary.json). The [benchmark](benchmark.md) explains the labels.
These are repeated measurements of 13 synthetic graders by the project authors. They cannot
establish real-world detection rates. CI compares fresh decisions and counts with the published data.

## Contribute an independent result

1. Choose a grader you maintain and have permission to evaluate. Keep private code and data local.
2. Before scanning, record the accepted answers, intended partial credit, expected label
   (weak, sound or graded by design), evidence for that label and the grader revision.
   Have a second reviewer hold the labels until results are saved.
3. Freeze the scanner version, probes, task set and seed. Keep related grader variants in
   the same group. Run once, save the card, then reproduce from a clean environment.
4. Compare outcomes against the held labels. Count findings, misses, false alarms, calibration
   failures and inconclusive runs separately. Report independent grader counts alongside scans.
5. Review disagreements with the author. Keep corrections separate from the original run.
   Disclose sensitive findings [privately](https://github.com/ranjeetds/hackfloor/blob/main/SECURITY.md).
   Share only approved, redacted material.

[Submit a public replication](https://github.com/ranjeetds/hackfloor/issues/new?template=replication.yml)
or [contribute a synthetic fixture](https://github.com/ranjeetds/hackfloor/blob/main/CONTRIBUTING.md).
