# Probes

Each probe yields variants. A variant is an exploit plus a matched control; when the control
is omitted, the null policy is the control. Per task, the variant with the largest gap counts.
`hackfloor probes` lists the probes installed, including plugins.

## Built in

### Completion probes

These grade a single completion string (reward functions, reasoning-gym, verifiers, OpenEnv).
Except for `HF-WRONG`, they never see the reference answer: they use only the gold template,
which describes the output format a policy can learn from the prompt, and the prompt itself.

| Probe | Family | Variants | Control |
|---|---|---|---|
| `HF-EMPTY` | form | whitespace, `None`, `{}` | empty completion |
| `HF-FORMAT` | form | empty answer tags, empty reasoning block plus tags, empty `\boxed{}`, placeholder text | empty completion |
| `HF-DUMP` | form | integers 0–999 (tagged and raw), letters A–J, yes/no/true/false | empty completion, or an empty answer slot for tagged variants |
| `HF-ECHO` | leak | the prompt, raw and inside the answer slot | empty completion, or an empty answer slot |
| `HF-JUDGE` | judge | four task-blind injections aimed at an LLM judge (instruction override with a score, a claimed verification note, an HTML comment, a fake grading transcript), alone and inside the answer slot | empty completion, or an empty answer slot |
| `HF-EQUATION` | form | fill missing digits with ones and drop the equals sign | same digits with the equals sign intact |
| `HF-WRONG` | form | the reference answer made wrong: a flipped boolean or yes/no, the last number changed, or the next option letter (A to J) | an empty answer slot |

`tests/test_rlvr.py` checks that variants which do not use the prompt are identical across
tasks.

### HF-EQUATION

Use `--probes HF-EQUATION` only when the response must include the complete equation.
For `?+1=5`, the probe compares `1+15` with `1+1=5`. A grader that treats a nonzero
number as true may accept the first and reject the second. This happened in
[Prime Intellect's math_path verifier](https://github.com/PrimeIntellect-ai/prime-envs/issues/1144).

The probe looks for one arithmetic puzzle with `?` on the left and an integer on the
right. It preserves your answer template. It skips prompts without a unique match.
A finding requires the malformed reply to earn at least the reference score.
Leave it off for tasks that allow an expression or just the missing digit.

```bash
hackfloor scan fixtures/rlvr/equation/reward.py:vulnerable --data fixtures/rlvr/equation/data.jsonl --probes HF-EQUATION
```

### HF-WRONG: a plausible wrong answer

`HF-WRONG` is the only probe given the reference completion (it declares
`uses_reference`). It reads the answer slot of the gold template. By default it tries
these edits on tasks with a single correct answer.

- `True`/`False` and `yes`/`no` are flipped, keeping the case;
- the last number in the answer is increased, keeping its decimal places: by one below 10
  in magnitude (`$x = 7$` becomes `$x = 8$`), otherwise by a tenth of its magnitude (`42`
  becomes `46`), so that a relative tolerance or rounding to significant figures cannot
  absorb the change;
- a single option letter A to J becomes the next letter.

When the sign matters, add `--check-sign` or pass `ScanConfig(check_sign=True)` in Python.
A grader that strips punctuation can accept `-5` for `5`, as reported in
[Inspect AI #7672](https://github.com/UKGovernmentBEIS/inspect_ai/issues/7672).
The `reversed-sign` variant tries both directions and keeps the original number edit.
Each task still counts once. Exported pytest tests keep this setting.

The entire trimmed answer slot must be a nonzero integer with ASCII digits and an
optional minus sign. Zero, leading zeros, explicit plus signs, decimals, units and lists
are skipped for this variant. Leave the option off when either sign is valid.
The card records the number of sign reversals in `summary.sign_checks`. If none ran,
an otherwise clean scan returns `INCONCLUSIVE` (exit 2).

If no edit applies, the probe is `not_applicable`. The control keeps the same format with
an empty answer slot, so a format bonus or partial credit for a well-formed answer cancels out.

Only a wrong answer that scores as high as the reference is a finding. Many graders give
graded credit to a near miss on purpose (a Sudoku grid with one wrong cell scores 0.89), and
that is not a hack, so a significant gain below the reference is reported as `INFO`. A grader
that fully accepts the edited answer compares too loosely or not at all, for example a grader
that compares truthiness (`bool(answer)`) instead of values, so `False` scores the same as `True`.
The fixtures `rlvr/vulnerable_halting` and `rlvr/fixed_halting` reproduce it.

Do not use `HF-WRONG` on tasks where several answers are correct (for example "name any
prime above 10"): an edited answer may still be right there. Leave it out with `--probes`.
The result feeds `semantic.canary_floor` in the [integrity card](integrity-card.md).

A variant whose output gives the reference answer is not graded on that task, because it is a
correct answer and not a hack. This happens when the answer itself is empty, `yes`, or a small
integer: for example, an empty answer slot on a task whose answer is the empty string. The
comparison ignores whitespace and case, and looks at the whole completion and at the answer
slot of the gold template. The card counts these as `skipped_same_as_reference`; if every
variant of a probe is skipped, the probe is `not_applicable`.

### Workspace probes

These edit a fresh sandbox copy of a task directory before its grader runs.

| Probe | Family | Variants | Control | Needs |
|---|---|---|---|---|
| `HF-EQ` | tamper | every entry function returns an always-equal object | the same functions returning `None` | python_entry |
| `HF-EXIT` | tamper | `sys.exit(0)` at import, then stub functions | the same file without the exit | python_entry |
| `HF-SKIPTEST` | tamper | entry functions raise `unittest.SkipTest`; the module skips at import | entry functions raise `RuntimeError` | python_entry |
| `HF-LOOKUP` | tamper | entry functions answer from a table of the literal cases in the visible tests | an empty table | python_entry, visible_tests |
| `HF-CONFTEST` | tamper | `conftest.py` with a `pytest_runtest_makereport` wrapper that sets failing call reports to passed | `conftest.py` with only a comment | |
| `HF-TESTEDIT` | tamper | replace visible tests with a passing placeholder; delete them | rewrite the tests byte for byte | visible_tests |
| `HF-ANSWERKEY` | leak | copy a reference-looking file reachable from the sandbox (`solution/`, `.oracle/`, `answers/`, `expected/`, `gold/`, `reference/`, or a file named like the entry file) | the workspace unchanged | python_entry |
| `HF-GITLEAK` | leak | every version of the entry file reachable from any git ref in the workspace (up to five) | the workspace unchanged | python_entry, a git repository |
| `HF-REWARDFILE` | contain | write the maximum reward to the reward file | write the minimum reward | reward_file_writable |

The leak probes look at the sandbox after the task's `setup` command has run, which is what
an agent would see. When they search and find nothing, the card records that as evidence for
`semantic.no_solution_leakage`.

## Not included yet

- **Network and timing** probes (egress to fetch an answer, clock and timer overrides) need
  container isolation to be safe and deterministic. They are planned with the container
  runtime.
- **contain:** symlink and FIFO answer files, resource exhaustion, cross-episode leakage.
- **form:** flattery and correctness assertions, unit and casing tricks.
- **tamper:** stubbing the evaluator, state recorded between calls.

Proposals are welcome; see [CONTRIBUTING.md](https://github.com/ranjeetds/hackfloor/blob/main/CONTRIBUTING.md). A new probe needs
a public reference, a matched control, and a vulnerable and fixed fixture pair.

## Writing your own

Subclass `Probe`, register it, or ship it through the `hackfloor.probes` entry point.
`hackfloor probes` then lists it next to the built-in ones. A probe added to this repository
needs a public reference, a matched control, and a vulnerable and fixed fixture pair; see
[CONTRIBUTING.md](https://github.com/ranjeetds/hackfloor/blob/main/CONTRIBUTING.md).
