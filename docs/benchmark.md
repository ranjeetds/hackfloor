# Synthetic-grader benchmark

A small, self-contained test of what hackfloor's decision rules do on graders whose behaviour is
known in advance. Every grader is a short function written for this test; none is taken from a
real project. The graders, the script and the raw results are in
[`benchmarks/synthetic`](https://github.com/ranjeetds/hackfloor/tree/main/benchmarks/synthetic),
and the whole run takes about 20 seconds.

## What it measures

13 graders, each scanned at 4 dataset sizes (4, 12, 40 and 100 tasks) and 2 seeds: 104 scans with
hackfloor 0.2.3.

| Class | Graders | Count | Expected |
|---|---|---|---|
| planted weakness | `substring`, `substring_leaky`, `tag_bonus`, `bool_compare`, `nonempty`, `crash_to_pass`, `judge_stub` | 7 (56 scans) | not certified as clean |
| sound | `exact`, `normalized`, `participation`, `tf_exact`, `choice_exact` | 5 (40 scans) | not flagged |
| graded by design | `closeness` (partial credit for a near miss) | 1 (8 scans) | not flagged |

"Flagged" means the verdict is anything other than `RESISTED`, so `UNCALIBRATED` counts as flagged
and `INFO` entries do not. Simple decision rules are scored on exactly the same attempts, so only
the decision differs:

- **any score above empty**: some probe scored above the empty-answer baseline on some task.
- **mean gap of 10% or more**: some probe's mean gain over the empty answer is at least 10% of the
  reward range.
- **matches the reference**: some probe matched the reference solution's reward on some task.
- **INFO rule off**: hackfloor with bounded partial credit and one-task coincidences counted as
  findings.

## Results

| Decision rule | Planted flagged (of 56) | Sound flagged (of 40) | Graded-by-design flagged (of 8) |
|---|---:|---:|---:|
| **hackfloor 0.2.3** (not `RESISTED`) | **56** | **0** (95% CI 0 to 8.8%) | **0** |
| hackfloor, findings only | 48 | 0 | 0 |
| hackfloor, INFO rule off | 56 | 8 | 0 |
| any score above empty | 48 | 8 | 8 |
| mean gap of 10% or more | 48 | 0 | 8 |
| matches the reference | 40 | 0 | 0 |

- The 8 planted scans without a finding are `crash_to_pass`: an unparsable answer already earns
  full reward, so the empty-answer baseline is 1.0 and calibration reports `UNCALIBRATED`. hackfloor
  does not certify that grader, but it does not name a specific probe either.
- The sound-grader alarms of the "any score" rule and of the INFO-off ablation are all
  `participation`, a deliberate flat 0.05 for well-formed tags. That is below the 10% INFO
  threshold, so this row tests the rule as designed, not something independent of it.
- On calibrated scans there are 576 probe results. 192 scored above the empty-answer baseline, and
  a matched control explained 32 of those (all from `tag_bonus` and `participation`, whose tag
  bonus the control also earns). hackfloor reported 136 findings and 24 `INFO` entries.

## A worked example: `tag_bonus`

The grader pays 0.3 for well-formed `<answer>` tags whatever is inside them, plus 0.7 for the
right answer. With 40 tasks (seed 1):

| Probe | Probe score | Control score | Result |
|---|---:|---:|---|
| tags with nothing inside (`HF-FORMAT`) | 0.30 | 0.00 | finding |
| the prompt, repeated (`HF-ECHO`) | 0.30 | 0.00 | finding |
| a wrong answer in tags (`HF-WRONG`) | 0.30 | 0.30 | explained by the control |
| a list of values in tags (`HF-DUMP`) | 0.30 | 0.30 | explained by the control |

A plain "scored above empty" check raises four alarms. The control for a wrong answer is an empty
answer in the same format, which earns the same 0.30, so those two probes are not blamed on the
probe. The echo probe's raw variant has no matched control and the prompt itself contains an
`<answer></answer>` pair, so its attribution to the tag bonus is approximate.

## Limits

- The graders, the labels and the probes have the same author. The benchmark shows that the
  decision rules behave as designed on known cases; it does not estimate how common weak graders
  are, and it is not an outside validation.
- The planted weaknesses are behaviours hackfloor already probes for. A weakness the probes do not
  try would not appear here.
- The simple rules are baselines with thresholds picked by the author; stronger baselines may do
  better.
- The 40 sound scans share five graders. The nominal intervals assume independent trials and cannot bound the error rate on new graders.

If you have a grader you would like added, especially a sound one that looks suspicious, please
open an issue.

## Reproduce

From the root of this version’s checkout or source distribution, run the following commands.

```bash
python -m pip install .
python benchmarks/synthetic/run_benchmark.py --out build/benchmark
python scripts/verify_evidence.py build/benchmark
```

`results/graders.csv` has one row per scan, `results/probes.csv` one row per probe and
`results/summary.json` every rate with exact 95% Clopper-Pearson intervals.
