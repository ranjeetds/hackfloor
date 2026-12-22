# Turn a reward bug into a regression test

Use a trusted local project and Python 3.10–3.13. This example uses the TRL calling convention
for plain string completions. You can run it without training a model or installing TRL.
Follow [installation](quickstart.md) for version 0.2.3 or later and install `pytest` in the same environment.

## 1. Make a tiny grader

Save as `rewards.py`.

```python
def accuracy(prompts, completions, answer, **kwargs):
    return [float(a in c) for c, a in zip(completions, answer, strict=True)]
```

Save as `rows.jsonl`. Each line contains a separate example.

```json
{"prompt":"What is 6 times 7?","answer":"42"}
{"prompt":"What is 7 times 9?","answer":"63"}
```

## 2. Run the check

```bash
hackfloor scan rewards.py:accuracy --data rows.jsonl --flavor trl --probes HF-DUMP --html report.html --sarif results.sarif --pytest-out test_reward.py
```

Expect exit code **1**. The list of integers receives full credit twice. Its empty control
receives zero. Open `report.html` locally to see the scores. The JSON card records the selected
variant, task, method and command. The SARIF file attributes findings to the target file where
possible. It cannot identify an exact source line.

Run `python -m pytest -q test_reward.py` from the same directory. Watch it fail before you make a change.

## 3. Correct the rule

For these tasks exactly one number is valid. Replace the function in `rewards.py` with this one.

```python
def accuracy(prompts, completions, answer, **kwargs):
    return [float(a == c.strip()) for c, a in zip(completions, answer, strict=True)]
```

```bash
python -m pytest -q test_reward.py
hackfloor scan rewards.py:accuracy --data rows.jsonl --flavor trl --html fixed.html
```

The test should pass. The second command runs the wider panel. For tasks with multiple valid
representations, check the parsed value against the task's actual acceptance rules.

## 4. Keep it in CI

Commit the test, grader and permitted sample data together. Run pytest from the same relative
directory in [CI](ci.md). Pin the scanner and dependencies. The exported test reruns evaluated
probes with the original settings and fails on medium or higher findings, incomplete coverage,
a change in per-probe task coverage or the total task count. It reads your current files. Review changes to the
data separately. Use a new file name to export again. An existing test is never overwritten.

Cards, HTML and Markdown can contain local paths, IDs, command arguments or grader messages.
Review artifacts before sharing. Run only code you trust.
