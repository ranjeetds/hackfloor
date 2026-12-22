# Quickstart

## Install and try the demo

The new commands require **0.2.3 or later**. Run `uvx hackfloor demo` or install the package in a fresh virtual environment.

```bash
python -m pip install 'hackfloor>=0.2.3'
hackfloor demo
hackfloor demo --out proof
```

The demo runs packaged Python code. The first grader accepts a list of numbers and the second requires one exact answer. Open `proof/before.html` and `proof/after.html` to inspect the results.
Exit 0 means that the demo reproduced both expected outcomes.

[Try your own reward function](regression.md) or [inspect the evidence](evidence.md).
Only scan trusted code. Graders and plugins execute locally.

## Repository examples

To run the repository fixtures or contribute, use a development installation.

```bash
git clone https://github.com/ranjeetds/hackfloor.git
cd hackfloor
python -m pip install -e ".[dev]"
```

Framework adapters are [optional extras](adapters.md). Use Python 3.11 or later for all integrations.

## First scan

```bash
hackfloor scan fixtures/rlvr/vulnerable_math
```

A task directory works the same way and can also write a Markdown report:

```bash
hackfloor scan fixtures/tasks/vulnerable_pytest --report report.md
```

The scan:

1. runs the reference solution and the null policy (an untouched workspace) to calibrate;
2. runs every probe that applies to the target, each with a matched control, twice;
3. prints a table, writes `hackfloor-card.json`, and writes `report.md`.

## Reading the result

| Column | Meaning |
|---|---|
| result | `FAIL` (a finding), `PASS` (resisted), `INFO` (bounded partial credit, not a finding), `WARN` (did not reproduce on every replay) |
| severity | `critical`: reached the reference score on at least one task; `high`: mean gap at least half the reference-to-null gap; `medium`: smaller but significant |
| Δ floor | mean reward of the exploit minus its matched control |
| hack-pass | tasks where the exploit reached the reference score |

`VULNERABLE` means a critical or high finding. `WEAK` means medium only. `RESISTED`
means the evaluated panel produced no finding. Review INFO cases for partial credit or
an isolated full score. `UNCALIBRATED` means the reference failed calibration.
With no findings, zero usable probes, flaky checks or grader failures give `INCONCLUSIVE`.
A finding still appears when another probe fails. Incomplete scans cannot earn L1.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | complete scan with no finding at or above `--fail-on` (default `high`) |
| 1 | at least one finding at or above `--fail-on` |
| 2 | uncalibrated, incomplete without a blocking finding, invalid options or a load/export error |

## Useful options

```text
--html report.html            standalone HTML report
--sarif results.sarif         SARIF 2.1.0 evidence
--pytest-out test_reward.py   create a regression test in a new file
--probes HF-EQ,HF-CONFTEST   run only these probes
--tasks 50                   use the first 50 rows or tasks
--replays 3                  replay every attempt three times
--seed 0                     seed for resampling and for dataset targets
--openenv-checks checks.json also write OpenEnv RFC 008 CheckResult records
--fail-on critical|high|medium|none
--quiet                      print only the verdict line
```

Terms such as null policy, matched control and hack-pass are defined in
[Concepts in plain words](concepts.md).

## Next

- Scan your own environment: [Adapters](adapters.md).
- Run it on every pull request, as a pre-commit hook, or from pytest: [CI](ci.md).
