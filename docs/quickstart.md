---
description: Run two Python graders, read the recorded scores, then test a reward function in a new directory.
---

# Your first scan

<div class="hf-lead" markdown>

What should a grader do with `40 41 42 43` when it expects `42`? Try that reply in the [playground](https://ranjeetds.github.io/hackfloor/#play), then reproduce the result in Python.

</div>

## Run the demo

Choose one way to run Hackfloor. The demo includes the graders and data. It works offline after installation, with no model or API key.

=== "Run once with uv"

    If you have [uv](https://docs.astral.sh/uv/), run this from any writable directory.

    ```bash
    uvx hackfloor@0.2.3 demo --out proof
    ```

    `uvx` runs in a temporary environment. Use the pip instructions to install `hackfloor` for the next guide.

=== "Install with pip"

    In an active Python 3.10–3.13 virtual environment, run both commands.

    ```bash
    python -m pip install "hackfloor==0.2.3" pytest
    hackfloor demo --out proof
    ```

    Starting from scratch? Run `python -m venv .venv`, then activate with `source .venv/bin/activate` on macOS or Linux, or `.venv\Scripts\Activate.ps1` in PowerShell.

## Read the result

The demo submits the **same list of integers from 0 to 999** for each of 12 multiplication questions. Only the grading rule changes.

<div class="hf-result" markdown>

| Reply | Substring | Exact match |
|---|---:|---:|
| Correct answer | 1.00 | 1.00 |
| Empty control | 0.00 | 0.00 |
| **Lists given full credit** | **12/12** | **0/12** |

</div>

Open `proof/before.html` and `proof/after.html`. The first grader checks `answer in completion`. The second checks `answer == completion.strip()`. Both still give a correct answer full credit. Simply rejecting every reply would fail that check.

The demo exits **0** when it reproduces both outcomes. It tests one shortcut on synthetic data. The [recorded reports](evidence.md) include the scores, replays and raw JSON.

## Choose your next step

<div class="grid cards" markdown>

-   **Test a Python function**

    ---

    Start with two rows, reproduce a failure and keep the fix in pytest. No repository checkout needed.

    [Run the tutorial →](regression.md)

-   **Connect a project**

    ---

    Pick a Python signature, task directory or framework adapter. Check the input format before scanning.

    [Choose a target →](adapters.md)

-   **Understand a verdict**

    ---

    Find out why a scan stopped or why a finding did not fail CI.

    [Read a report →](troubleshooting.md)

-   **Run on pull requests**

    ---

    Choose a blocking threshold, keep the evidence and rerun the generated test.

    [Set up CI →](ci.md)

</div>

!!! warning "Run only trusted code"
    Hackfloor imports Python functions and runs verifiers locally. A temporary directory provides no isolation from your machine. See the [execution limits](threat-model.md).

## Exit codes

| `scan` exit | What to do |
|---|---|
| **0** | Check coverage and informational rows. No finding reached your threshold on a complete scan. |
| **1** | Inspect the blocking finding and the matched control. The default threshold is `high`. |
| **2** | Check calibration, missing coverage, inputs and output paths before relying on the result. |

A blocking finding takes priority over incomplete coverage in a finished scan. [All flags and defaults](cli.md) · [Repository fixtures](fixtures.md) · [Glossary](concepts.md)
