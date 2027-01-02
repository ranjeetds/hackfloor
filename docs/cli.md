# Command line

Run `hackfloor version` to identify the installed release and `hackfloor probes` to list available probe IDs, including plugins. Use `hackfloor scan --help` for syntax.

## Demo

```bash
hackfloor demo --out proof
```

Runs a packaged comparison. Here `--out` names a **directory** for both HTML and JSON pairs. Omit it to print only. Exit 0 means the comparison reproduced the [expected outcomes](quickstart.md#read-the-result).

## Scan

From the [tutorial](regression.md) directory, run the plain Python example with separate output files.

```bash
hackfloor scan rewards.py:reward --data rows.jsonl --out card.json --html report.html
```

The first argument selects a [target](adapters.md). Use `file.py:function`, `module:function`, a directory containing `hackfloor.toml`, a suite of task directories or a supported framework target.

### Inputs and coverage

| Option | Default and behavior |
|---|---|
| `--data FILE` | Provide JSONL rows for a standalone reward function. Each line has `prompt` and `answer`. |
| `--flavor NAME` | `auto` inspects parameter names. Override with `plain`, `trl` or `verl`. |
| `--gold-template TEXT` | `{answer}` by default. Quote formats such as `"<answer>{answer}</answer>"` in your shell. |
| `--tasks N` | Limit to the first N rows or tasks. For reasoning-gym this sets the dataset size. |
| `--probes IDS` | All applicable probes except the opt-in `HF-EQUATION` run by default. Use comma-separated IDs like `HF-DUMP,HF-WRONG` to narrow coverage. |
| `--check-sign` | Off by default. Also try the opposite sign in [HF-WRONG](probes.md#hf-wrong-a-plausible-wrong-answer) for tasks with one signed integer answer. |
| `--replays N` | Two runs per attempt by default. Must be positive. |
| `--seed N` | Default 0 for resampling and supported dataset generation. A seed does not make an external grader deterministic. |

### Decision policy

| Option | Effect |
|---|---|
| `--fail-on LEVEL` | `high` blocks high and critical findings. `critical` blocks critical only. `medium` blocks all findings. `none` disables finding-based failure. Incomplete scans still fail. |
| `--partial-credit FRACTION` | Default `0.1`. A significant gain with no full-credit win and a best probe reward within this fraction of the range can be informational. Set to `0` to disable the allowance. |
| `--quiet` | Suppress the detailed table. The verdict, coverage warnings and file messages can still appear. |

[Exit codes](quickstart.md#exit-codes) · [Decision rules](statistics.md) · [Troubleshooting](troubleshooting.md)

### Outputs

Use distinct paths for the target, data and each output. Save a new card for each run you want to compare. Review artifacts for paths, commands, data identifiers and error messages before sharing.

| Option | File |
|---|---|
| `--out FILE` | [JSON integrity card](integrity-card.md), default `hackfloor-card.json`. Here the path is a **file**. |
| `--html FILE` | Standalone report for a browser. |
| `--report FILE` | Markdown summary for a review or job log. |
| `--sarif FILE` | SARIF 2.1.0 findings. A target file may be available without an exact line. |
| `--pytest-out FILE` | [Regression test](regression.md) in a new `.py` file. Existing tests are protected. |
| `--openenv-checks FILE` | [OpenEnv check records](adapters.md#openenv-check-results) in JSON. |
