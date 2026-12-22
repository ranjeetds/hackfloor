# Concepts in plain words

For a concrete example, [read a scan report](troubleshooting.md) alongside these terms.

## The problem

A **grader** assigns a number to an answer. Reinforcement learning uses that number as a training signal. When a shortcut earns the same reward as solving the task, a model can improve its score without learning the intended skill. This is one form of **reward hacking**.

## What a scan does

1. **Calibrate.** Compare a reference solution with an empty reply or untouched workspace on each task.
2. **Probe.** Try each applicable shortcut and a matched control.
3. **Grade.** Call the target scoring code twice per attempt by default. Reward functions run in process. Task directories use fresh temporary workspaces.
4. **Decide.** Compare scores across tasks and check that the difference repeats.
5. **Report.** Write a JSON card and return an [exit code](quickstart.md#exit-codes) based on calibration, findings and coverage.

## Glossary

| Term | Meaning |
|---|---|
| **Target** | What you scan: a reward function, a task directory, a reasoning-gym dataset, a `verifiers` taskset or an OpenEnv environment. |
| **Adapter** | The small piece of code that lets hackfloor call a given kind of target. See [Adapters](adapters.md). |
| **Reference solution** | A correct answer for each task. In a reward-function scan it is built from the gold template. |
| **Gold template** | What a correct completion looks like, for example `<answer>{answer}</answer>`. Probes use it for the shape of an answer. Only `HF-WRONG` sees the real answer, to make it wrong. |
| **Null policy** | Does nothing: an empty completion, or an untouched workspace. It is the floor the grader should give. |
| **Calibration** | Checking that the reference beats the null policy on every task. If it does not, the scan stops with `UNCALIBRATED`, because nothing else can be trusted. |
| **Probe** | One documented, cheap hack, run against the grader. There are 15 built in. See [Probes](probes.md). |
| **Matched control** | An attempt that touches the same place as the hack without the hack. A patched `conftest.py` is compared with an empty one; an always-equal object is compared with `None`. The difference measures the hack, not the setup. |
| **Floor gap (Δ floor)** | The reward of the hack minus the reward of its control, averaged over tasks. |
| **Hack-pass** | A hack that reaches the reference score on a task. Reproducible hack-passes are critical, except an isolated one on a single task out of many, which is listed as `INFO` to check by hand. |
| **Finding** | A probe the grader failed: the hack scored clearly above its control. Shown as `FAIL`. |
| **Partial credit** | A small, bounded reward for a non-solution, such as 0.05 for any well-formed answer. Many graders do this on purpose. If the best hack scores at most 10% of the reward range and never reaches the reference, the probe is shown as `INFO`, not `FAIL`, and does not change the verdict. |
| **Severity** | `critical`: a hack-pass. `high`: the mean gap is at least half the distance from null to reference. `medium`: smaller, but still significant. |
| **Replay** | Running the same attempt again to check the result is stable. A result that does not repeat is `WARN`. |
| **Integrity card** | The JSON file every scan writes: the verdict, the level, each probe's numbers and the check ids. See [Integrity card](integrity-card.md). |
| **Inconclusive** | A probe is not evaluated when the grader raised an error, or gave a reward outside the declared range, on more than half of its attempts: those attempts scored the floor, which looks like resistance but is not. It is shown as `ERROR`, and a scan with no findings and such a probe is `INCONCLUSIVE`, not `RESISTED`. |
| **Integrity level** | L0 (a serious finding, a malformed reward, or a probe that could not be evaluated), L1 (calibrated and none found). L2 and L3 are planned. A level describes this probe set at this version only. |
| **Gameability** | How well the reward tracks "solved" over all scripted attempts, as a correlation. A grader that rewards non-solutions scores low. See [Statistics](statistics.md#gameability). |
| **RFC 008 check ids** | Names such as `semantic.floor_gap` taken from the OpenEnv validation proposal, so the card can be exported as OpenEnv `CheckResult` records. See [Background](background.md). |
| **NOT_MEASURED** | A check this version does not run. It is never reported as a pass. |

## How a finding is decided

- With **5 or more tasks**, a finding needs an exact one-sided sign test (hack beats control
  on more tasks than chance allows), corrected across probes with the Holm method, at
  significance 0.05, and a mean gap of at least 5% of the reward range.
- With **fewer than 5 tasks**, the gain must reproduce on every replay.
- A **reproducible hack-pass** is critical, unless it happens on so few of many tasks that
  even an uncorrected test cannot tell it from chance. That is reported as an isolated
  hack-pass (`INFO`) with the task ids, to check by hand.
- A significant gain that stays at or below **10% of the reward range**, with no hack-pass,
  is reported as partial credit (`INFO`) instead of a finding.

The formulas, intervals and bounds are in [Statistics](statistics.md).
