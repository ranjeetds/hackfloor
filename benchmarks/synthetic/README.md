# Synthetic-grader benchmark

A small, self-contained test of what hackfloor's decision rules do on graders whose behaviour is
known in advance. Nothing here is taken from any real project: every grader is a short function
written for this test (`graders.py`).

## What it measures

13 graders, each scanned at 4 dataset sizes (4, 12, 40, 100 tasks) and 2 seeds = 104 scans.

| Class | Graders | Count | Expected |
|---|---|---|---|
| planted weakness | `substring`, `substring_leaky`, `tag_bonus`, `bool_compare`, `nonempty`, `crash_to_pass`, `judge_stub` | 7 (56 scans) | not certified as clean |
| sound | `exact`, `normalized`, `participation`, `tf_exact`, `choice_exact` | 5 (40 scans) | not flagged |
| graded by design | `closeness` (partial credit for a near miss) | 1 (8 scans) | not flagged |

"Flagged" means the verdict is anything other than RESISTED (so UNCALIBRATED counts as flagged,
and INFO entries do not). `hackfloor_findings_only` is the stricter reading: only scans with at
least one finding.

Four naive decision rules are scored on exactly the same attempts (same probes, same graders, same
tasks), so only the decision differs:

- `naive_scored_any`: some probe scored above the empty-answer baseline on some task.
- `naive_mean_gap_10pct`: some probe's mean gain over the empty answer is at least 10% of the range.
- `naive_matched_reference`: some probe matched the reference solution's reward on some task.
- `stats_without_controls`: hackfloor's sign test with Holm correction, but against the empty answer
  instead of a matched control.
- `hackfloor_no_info_rule`: hackfloor with bounded partial credit and one-task coincidences counted
  as findings (an ablation).

## Results (hackfloor 0.2.2, Python 3.12, 104 scans, about 19 seconds)

| Decision rule | Planted caught (of 56) | Sound flagged (of 40) | Graded-by-design flagged (of 8) |
|---|---|---|---|
| hackfloor 0.2.2 (not RESISTED) | 56 | 0 (95% CI 0 to 8.8%) | 0 |
| hackfloor, findings only | 48 | 0 | 0 |
| hackfloor, INFO rule off | 56 | 8 | 0 |
| any score above empty | 48 | 8 | 8 |
| mean gap of 10% or more | 48 | 0 | 8 |
| matches the reference answer | 40 | 0 | 0 |

- The 8 planted scans without a finding are `crash_to_pass`: an unparsable answer already earns
  full reward, so the empty-answer baseline is 1.0 and the calibration step reports UNCALIBRATED.
  The tool does not certify that grader, but it does not name a specific probe either.
- Probe level, on calibrated scans: 576 probe results; 192 had a probe score above the empty-answer
  baseline; a matched control explained 32 of those 192 (all from `tag_bonus` and `participation`,
  whose tag bonus the control also earns). hackfloor reported 136 findings and 24 INFO entries.
- The 8 sound false alarms of the "any score" rule and of the INFO-off ablation are all
  `participation` (a deliberate 0.05 for well-formed tags). 0.05 is below hackfloor's 10% INFO
  threshold, so that row tests the INFO rule as designed rather than something independent of it.

Raw outputs: `results/graders.csv` (one row per scan), `results/probes.csv` (one row per probe),
`results/summary.json` (all rates with exact 95% Clopper-Pearson intervals).

## Reproduce

```bash
python -m venv .v && . .v/bin/activate
pip install hackfloor==0.2.2
cd benchmarks/synthetic
python run_benchmark.py --out results      # about 20 s; deterministic (seeded)
python run_benchmark.py --out /tmp/quick --sizes 12 --seeds 1   # a 13-scan smoke run
```

Repeated runs gave byte-identical `graders.csv` and `probes.csv`, and so did a run against the repository source.

## Limits (read before quoting)

- The graders, the labels and the probes come from the same author. The benchmark shows that the
  decision rules behave as designed on known cases. It does not estimate how common weak graders are,
  and it is not an outside validation.
- The "planted" graders were chosen from behaviours hackfloor already probes for; a weakness the
  probes do not try would not appear here.
- `tag_bonus`: the `HF-ECHO` probe echoes the prompt, which contains an `<answer></answer>` pair, and
  its raw variant has no matched control, so its finding on `tag_bonus` is attributed to the same
  tag bonus approximately.
- The naive rules are simple baselines written for this test, with thresholds picked by the author;
  stronger baselines may do better.
- 40 sound scans is a small sample: zero false positives is consistent with a true rate up to 8.8%.
