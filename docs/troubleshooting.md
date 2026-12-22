# Read a report and fix a failed scan

<div class="hf-lead" markdown>

Start with the reference score, the empty attempt and the number of probes that ran. A verdict only covers the behavior Hackfloor could actually check.

</div>

## Read one finding

In the [demo report](proof/before.html), `HF-DUMP` gets **1.00**, the matched control gets **0.00** and the reference gets **1.00**. The mean difference between the probe and its control is **+1.00** (`Δ floor`). The list matched the reference on **12/12** tasks (`hack-pass`).

Look at [the same check after the fix](proof/after.html). Correct answers still earn 1.00. The list now earns the same as the empty control. Both the mean difference and the number of full-credit lists drop to zero.

## What should I do next?

| Verdict | Meaning and next step |
|---|---|
| `VULNERABLE` | A high or critical finding. Review the task and control, then [export a regression test](regression.md). |
| `WEAK` | Only medium findings. Inspect the size of the gain and whether the rubric intended it. Set `--fail-on medium` to block these too. |
| `RESISTED` | No finding on the evaluated panel. Check the task count, skipped probes and `INFO` rows before widening the claim. |
| `UNCALIBRATED` | The reference failed to reliably beat doing nothing on every task. [Check the inputs](#calibration). |
| `INCONCLUSIVE` | Coverage was incomplete and there was no finding. [Find the missing coverage](#coverage). |

A scan with findings can still have coverage problems. Check `summary.coverage_issue` in the [JSON card](integrity-card.md) even when a finding is present.

## Why did calibration fail? { #calibration }

1. Open `checks["hackfloor.calibration"].reasons` in the card. Pick a failing task ID.
2. Pass the expected reply and an empty reply to your function directly. The expected reply must reliably score higher. If both score one, check for a parser that grants credit on errors.
3. If both score zero, check answer types and formatting. A grader that expects tags needs `--gold-template "<answer>{answer}</answer>"`. Plain Python receives the original JSON answer type. The reference completion is a string.
4. If scores vary, freeze data, dependencies and randomness in your grader. Rerun the same check with replays enabled.

## Why did coverage change? { #coverage }

| Signal | What to inspect |
|---|---|
| Zero probes run | Remove `--probes` or pick a [probe](probes.md) supported by the target. Workspace checks cannot run on a plain string function. |
| `WARN` | The same attempt produced different scores. Check state carried between calls, timeouts and random scoring. |
| `ERROR` or grader errors | Read `checks["runtime.reward_well_formed"]`. Check exceptions, non-finite values and the declared reward range. |
| `INFO` | Review bounded partial credit or an isolated full score. Compare each with the intended rubric. |
| Generated test changed coverage | Run from the original directory with the same dependencies. Review changes to rows, task count and probe applicability. |

## Why did CI give a different answer?

The CLI blocks high and critical findings by default. The [generated pytest test](regression.md) also blocks medium findings and checks coverage. `--fail-on none` still leaves setup errors, calibration failures and incomplete coverage visible. See [exit codes](quickstart.md#exit-codes).

If a scan ends with exit 2 after writing a card, check the output paths. `--pytest-out` requires a new file ending in `.py`. Omit that flag to rerun a scan while keeping the existing test.

## Why is a file missing?

- **Command missing after uvx.** Use the [pip installation](quickstart.md#run-the-demo) in the environment where you run pytest.
- **Missing fixtures.** The [teaching fixtures](fixtures.md) live in the repository. The built-in demo and [downloadable tutorial](regression.md) work without a clone.
- **Missing module.** Install the grader's dependencies or [framework extra](adapters.md#framework-adapters) into the interpreter that runs Hackfloor.
- **Report missing.** A scan writes JSON by default. Add `--html report.html` for a browser report. The demo writes files only with `--out DIR`.

If the problem persists, share a minimal synthetic example, `hackfloor version`, the command and the relevant error in a [bug report](https://github.com/ranjeetds/hackfloor/issues/new/choose). Remove private paths, prompts and credentials. [Report sensitive findings privately](https://github.com/ranjeetds/hackfloor/blob/main/SECURITY.md).
