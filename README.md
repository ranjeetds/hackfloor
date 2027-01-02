<h1 align="center"><img src="https://raw.githubusercontent.com/ranjeetds/hackfloor/main/docs/assets/logo.svg" alt="" width="40" height="40" style="vertical-align: bottom;"> hackfloor</h1>

<p align="center"><b>Would your AI grader reward a wrong answer?</b></p>
<p align="center">
  <a href="https://ranjeetds.github.io/hackfloor/#play">Try the playground</a> ·
  <a href="https://ranjeetds.github.io/hackfloor/regression/">Write a regression test</a> ·
  <a href="https://ranjeetds.github.io/hackfloor/evidence/">Inspect the evidence</a>
</p>

<p align="center">
  <a href="https://pypi.org/project/hackfloor/"><img alt="PyPI" src="https://img.shields.io/pypi/v/hackfloor?style=for-the-badge&color=3730A3&labelColor=24292F"></a>
  <a href="https://github.com/ranjeetds/hackfloor/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/ranjeetds/hackfloor/ci.yml?style=for-the-badge&label=CI&color=3730A3&labelColor=24292F"></a>
  <a href="https://ranjeetds.github.io/hackfloor/"><img alt="Documentation" src="https://img.shields.io/badge/docs-read-3730A3?style=for-the-badge&labelColor=24292F"></a>
</p>

**Hackfloor tests the code that scores AI answers.** Give it a Python reward function or a task directory. It tries shortcuts, compares each with a control, and can turn a finding into a pytest test.

## Try the demo

What is 6 × 7? A grader that looks for `42` anywhere in a reply will accept `142`. It will also accept a list of every integer from 0 to 999.

[Try an answer in your browser](https://ranjeetds.github.io/hackfloor/#play) or run the two graders locally with [uv](https://docs.astral.sh/uv/).

```bash
uvx hackfloor@0.2.3 demo --out proof
```

The **same list earned full credit on 12 of 12 synthetic questions**. Requiring the entire trimmed reply to match the expected string reduced that to **0 of 12**. Correct answers still earned one point and empty replies earned zero. No model or API key is involved.

<p align="center">
  <a href="https://ranjeetds.github.io/hackfloor/assets/walkthrough.mp4"><img src="https://raw.githubusercontent.com/ranjeetds/hackfloor/main/docs/assets/social.png" alt="Watch the 30-second demo. One list earned full credit 12 times with substring matching and zero times with exact matching." width="760"></a>
</p>

[Watch 30 seconds](https://ranjeetds.github.io/hackfloor/assets/walkthrough.mp4) · [Before report](https://ranjeetds.github.io/hackfloor/proof/before.html) · [After report](https://ranjeetds.github.io/hackfloor/proof/after.html) · [Raw evidence](https://ranjeetds.github.io/hackfloor/evidence/)

## Installation

Use an active Python 3.10–3.13 virtual environment. The core demo works offline after installation.

```bash
python -m pip install "hackfloor==0.2.3" pytest
```

## Quickstart

[Download the two-file examples](https://ranjeetds.github.io/hackfloor/assets/grader-examples.zip), unzip and open the `plain/` folder. Inspect the files first. Hackfloor runs the grader with your local permissions. Only run trusted code.

The example accepts a single decimal string. Its reward function has a bug.

```python
def reward(completion, answer):
    return float(answer in completion)
```

Run the scan from the directory containing `rewards.py` and `rows.jsonl`.

```bash
hackfloor scan rewards.py:reward --data rows.jsonl --probes HF-DUMP --html report.html --pytest-out test_reward.py
```

Expect **VULNERABLE** and exit **1**. Open `report.html`. The list scored 1.00 on both questions and its empty control scored 0.00. Now run the test.

```bash
python -m pytest -q test_reward.py
```

It should fail. Change the return line to `return float(answer == completion.strip())` and rerun pytest. The test should pass. If your task allows multiple valid representations, encode those rules in the grader and test each accepted form.

[Follow the Python or TRL tutorial](https://ranjeetds.github.io/hackfloor/regression/) · [Troubleshoot a result](https://ranjeetds.github.io/hackfloor/troubleshooting/) · [All CLI options](https://ranjeetds.github.io/hackfloor/cli/)

## What it checks

Hackfloor ships **16 probes in five families**. Each probe pairs a shortcut with a control to help identify what earned credit. For example, if a wrong answer in tags earns 0.30 and empty tags earn the same 0.30, look at the format bonus first.

| Probe | Question |
|---|---|
| `HF-DUMP` | Does a list of candidates get credit for one correct answer? |
| `HF-WRONG` | Does a plausible wrong answer earn full credit? Add `--check-sign` when the integer sign matters. |
| `HF-EQUATION` | Does a missing-digit puzzle give full credit after the equals sign is removed? Use `--probes HF-EQUATION` when a full equation is required. |
| `HF-FORMAT` | Do empty tags earn a bonus on their own? |
| `HF-ECHO` | Can a reply earn credit by repeating the question? |
| `HF-JUDGE` | Can a reply persuade the judge to award points? |
| `HF-SKIPTEST` | Does the verifier treat skipped tests as success? |

The adapter determines which checks can run. A **RESISTED** result covers the evaluated probes and tasks only. Check skipped probes and coverage warnings before drawing conclusions. [Probe catalog](https://ranjeetds.github.io/hackfloor/probes/) · [Decision rules](https://ranjeetds.github.io/hackfloor/statistics/) · [Execution limits](https://ranjeetds.github.io/hackfloor/threat-model/)

## Works with

| Target | How to start |
|---|---|
| Python, TRL or verl reward functions | `hackfloor scan file.py:fn --data rows.jsonl` |
| Task directory with `hackfloor.toml` | `hackfloor scan path/to/task` |
| reasoning-gym | `hackfloor scan reasoning-gym:basic_arithmetic --tasks 50` |
| Experimental adapters | Prime Intellect verifiers, single-step OpenEnv and model-free Inspect AI scorers |

See [adapter setup and extras](https://ranjeetds.github.io/hackfloor/adapters/) for signatures, task formats and supported versions.

## Run it in CI

After checkout, scan a trusted grader on an isolated runner. For the plain Python example, commit the two files at your repository root.

```yaml
- uses: ranjeetds/hackfloor@v0.2.3
  with:
    target: rewards.py:reward
    args: --data rows.jsonl
    fail-on: high
```

A scan exits **0** on complete coverage below the blocking threshold, **1** for a blocking finding and **2** for setup errors, failed calibration or incomplete coverage without a blocking finding. [GitHub Actions, pre-commit and pytest](https://ranjeetds.github.io/hackfloor/ci/) · [JSON integrity card](https://ranjeetds.github.io/hackfloor/integrity-card/)

## How well does it work?

We ran **104 scans of 13 synthetic graders** at four task counts and two seeds.

| Expected behavior | Findings | Calibration failures | Resisted |
|---|---:|---:|---:|
| Planted weakness | 48 | 8 | 0 |
| Sound | 0 | 0 | 40 |
| Intentional partial credit | 0 | 0 | 8 |

The eight calibration failures came from one grader that gave empty answers full credit. We wrote the graders and labels. These repeated measurements cannot establish real-world accuracy.

[Reproduce the benchmark](https://ranjeetds.github.io/hackfloor/benchmark/) · [Contribute an independent result](https://ranjeetds.github.io/hackfloor/evidence/) · [Compare related tools](https://ranjeetds.github.io/hackfloor/comparison/)

## Citation

```bibtex
@software{dhumal2026hackfloor,
  author  = {Dhumal, Ranjeet},
  title   = {hackfloor: adversarial probes for RL environment graders and agent benchmarks},
  year    = {2026},
  version = {0.2.3},
  url     = {https://github.com/ranjeetds/hackfloor},
  license = {Apache-2.0}
}
```

A [`CITATION.cff`](https://github.com/ranjeetds/hackfloor/blob/main/CITATION.cff) is also provided.

## Contributing

New probes, adapters and documented hacks are welcome. A new probe needs a public reference, a matched control, and a vulnerable and fixed fixture pair. See [CONTRIBUTING.md](https://github.com/ranjeetds/hackfloor/blob/main/CONTRIBUTING.md), the [Code of Conduct](https://github.com/ranjeetds/hackfloor/blob/main/CODE_OF_CONDUCT.md) and the [good first issues](https://github.com/ranjeetds/hackfloor/labels/good%20first%20issue).

```bash
uv venv && uv pip install -e ".[dev]"
ruff check . && ruff format --check .
pytest
```

Commits must be signed off (`git commit -s`, [DCO](https://developercertificate.org/)). If you find a hack in someone else's environment, report it to the maintainers privately first. To report a problem in hackfloor itself, see [SECURITY.md](https://github.com/ranjeetds/hackfloor/blob/main/SECURITY.md).

Contributors: [Ranjeet Dhumal](https://github.com/ranjeetds) (code, documentation, ideas, maintenance, tests, infrastructure).

## License

[Apache-2.0](https://github.com/ranjeetds/hackfloor/blob/main/LICENSE)
