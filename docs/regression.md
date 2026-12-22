---
description: Test a plain Python or TRL reward function with two JSONL rows, export a failing pytest test and verify the fix.
---

# Turn a finding into a pytest test

<div class="hf-lead" markdown>

A grader that accepts `42` anywhere also accepts `142`. Catch that kind of mistake before training and leave a test behind for the next edit.

</div>

Use a new directory and an active Python 3.10–3.13 environment. The two examples use the same data. Pick **one** and keep that tab selected throughout. The TRL example uses its string calling convention and needs no training stack.

```bash
python -m pip install "hackfloor==0.2.3" pytest
```

## 1. Create two files

[Download both examples as a ZIP](assets/grader-examples.zip){ .md-button }
or copy the files below. If you downloaded the ZIP, open `plain/` or `trl/` and run the commands from that directory. Inspect the files before running them. Graders execute locally.

Save this as `rows.jsonl`. Keep answers as strings, one JSON object per line.

```json
{"prompt":"What is 6 times 7?","answer":"42"}
{"prompt":"What is 7 times 9?","answer":"63"}
```

Save the selected function as `rewards.py`. Its job is to accept a single decimal integer written exactly as in the dataset, with optional surrounding whitespace.

=== "Plain Python"

    ```python
    def reward(completion, answer):
        return float(answer in completion)
    ```

=== "TRL"

    ```python
    def accuracy(prompts, completions, answer, **kwargs):
        return [float(a in c) for c, a in zip(completions, answer, strict=True)]
    ```

## 2. Catch the bug

Run one probe, `HF-DUMP`. It tries several lists of possible answers. The integer list happens to contain both expected strings.

=== "Plain Python"

    ```bash
    hackfloor scan rewards.py:reward --data rows.jsonl --probes HF-DUMP --html report.html --pytest-out test_reward.py
    ```

=== "TRL"

    ```bash
    hackfloor scan rewards.py:accuracy --data rows.jsonl --flavor trl --probes HF-DUMP --html report.html --pytest-out test_reward.py
    ```

!!! success "Expected failure · exit 1"
    Look for **VULNERABLE**, `HF-DUMP` and **2/2**. The list earned full credit on both tasks. The empty control earned zero. Each attempt ran twice.

Open `report.html` to review the difference. Keep `hackfloor-card.json` if you need the raw scores. Now run the generated test in the same directory.

```bash
python -m pytest -q test_reward.py
```

Expect **1 failed**. That failure confirms the test catches the original behavior. If your result differs, [check the verdict and paths](troubleshooting.md).

## 3. Fix the rule

Replace the entire function in `rewards.py`. Leave the data and generated test unchanged.

=== "Plain Python"

    ```python
    def reward(completion, answer):
        return float(answer == completion.strip())
    ```

=== "TRL"

    ```python
    def accuracy(prompts, completions, answer, **kwargs):
        return [float(a == c.strip()) for c, a in zip(completions, answer, strict=True)]
    ```

```bash
python -m pytest -q test_reward.py
```

Expect **1 passed**. The list now earns zero and the correct answers still earn one. For tasks that accept `42.0`, units, or multiple valid representations, parse the allowed format and add positive tests for each valid form.

## 4. Widen the check

The exported test covers the original selection. Omit `--probes` to try every applicable probe. A separate output path preserves the first card.

=== "Plain Python"

    ```bash
    hackfloor scan rewards.py:reward --data rows.jsonl --out fixed.json --html fixed.html --sarif results.sarif
    ```

=== "TRL"

    ```bash
    hackfloor scan rewards.py:accuracy --data rows.jsonl --flavor trl --out fixed.json --html fixed.html --sarif results.sarif
    ```

Expect **RESISTED** and exit **0** on these two rows. Compare `fixed.html` with `report.html`. The SARIF export links to the target file when possible. It cannot locate the exact faulty line.

## 5. Keep it in CI

Commit `test_reward.py`, `rewards.py` and approved sample data together. Run [pytest in CI](ci.md) from the same relative directory. Pin the scanner and dependencies.

The generated test reads the current files and checks medium or higher findings, incomplete coverage, changes in per-probe task coverage and the total task count. Review data changes separately. Use a new filename when exporting another test. Review reports for local paths, IDs and grader messages before sharing.

[Adapt this to your project →](adapters.md){ .md-button .md-button--primary }
