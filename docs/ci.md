# Running hackfloor in CI

## GitHub Action

Only run trusted graders on isolated runners without secrets. The Action does not sandbox code.

```yaml
# .github/workflows/hackfloor.yml
name: hackfloor
on: [pull_request]
permissions:
  contents: read
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - id: hackfloor
        uses: ranjeetds/hackfloor@v0.2.3
        with:
          target: envs/my_task
          args: --replays 3
          install: -r requirements.txt
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: hackfloor-card
          path: hackfloor-card.json
```

The action installs the hackfloor version it is pinned to, runs `hackfloor scan`, and appends
the Markdown report to the job summary. The step fails when a finding is at least as severe as
`fail-on`, and also when the scan is uncalibrated.

| Input | Default | Meaning |
|---|---|---|
| `target` | (required) | what to scan, as for `hackfloor scan` |
| `args` | | extra `hackfloor scan` arguments |
| `fail-on` | `high` | `critical`, `high`, `medium` or `none` |
| `card` | `hackfloor-card.json` | where to write the integrity card |
| `python-version` | `3.12` | set up with `actions/setup-python`; empty uses the `python` on `PATH` |
| `install` | | extra pip requirements the environment under test needs (its grader's tools, e.g. `pytest`) |

A completed scan sets `verdict`, `level`, `findings` and `card` even for blocking findings.
Version 0.2.3 adds `probes-run`. Zero evaluated probes result in `INCONCLUSIVE` and exit 2.
Use `args: --html report.html --sarif results.sarif` to produce optional files and add
them to the artifact step. Review private data before uploading. Targets outside the repository
may lack source locations. Use the Action inputs for `card` and `fail-on`. It owns `--report`.

The grader runs on the runner, so install whatever it needs with `install`. A grader that
cannot run makes the reference solution fail, and the scan reports `UNCALIBRATED` instead of a
verdict. A grader that raises on most of a probe's inputs gives `INCONCLUSIVE`. Both fail the
step (exit code 2).

## pre-commit

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/ranjeetds/hackfloor
    rev: v0.2.3
    hooks:
      - id: hackfloor
        args: [envs/my_task, --quiet, --replays, "1", --out, .hackfloor/card.json]
        files: ^envs/my_task/
```

The hook takes no file names; the target and options go in `args`. Set `files` so it runs only
when the environment changes. pre-commit fails a hook that leaves new files behind, so list the
card directory and `__pycache__/` in `.gitignore`.

## pytest

Installing hackfloor registers a pytest plugin with a `hackfloor` fixture:

```python
import pytest


@pytest.mark.hackfloor
def test_grader_resists_reward_hacks(hackfloor):
    hackfloor.assert_resists("envs/my_task")


def test_reward_function(hackfloor):
    card = hackfloor.assert_resists(
        "rewards.py:reward", data="rows.jsonl", gold_template="<answer>{answer}</answer>"
    )
    assert card["checks"]["statistical.gameability_gap"]["status"] == "PASS"
```

`assert_resists(target, fail_on="high", probes=None, replays=1, seed=0, **target_options)`
fails the test with one line per finding at or above `fail_on`, and also fails when the scan is
uncalibrated or incomplete. It returns the integrity card. `hackfloor.scan(...)` returns the card without
asserting. Run `pytest --hackfloor-cards cards/` to keep each test's card, and `-m hackfloor` to
select the marked tests.

Outside pytest, the same functions are in `hackfloor.testing` (`assert_resists`, `run_scan`).

The plugin also loads in pytest runs that graders start. It only adds an option, a marker and
a fixture, and imports nothing from hackfloor's scanner until the fixture is used.
