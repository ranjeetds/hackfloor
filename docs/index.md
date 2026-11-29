---
hide:
  - navigation
---

# hackfloor

**hackfloor checks whether your RL reward function or benchmark grader can be fooled by
answers that don't solve the task.** It tries cheap, well-known reward hacks against your
grader, each next to a harmless control, and reports which ones were rewarded. Think of it
as a unit test for your grader.

<p align="center">
  <img src="assets/hero-light.png#only-light" alt="A hackfloor scan of the bundled vulnerable_math fixture: three probes marked as findings, verdict VULNERABLE" width="800">
  <img src="assets/hero-dark.png#only-dark" alt="A hackfloor scan of the bundled vulnerable_math fixture: three probes marked as findings, verdict VULNERABLE" width="800">
</p>

The scan above is real, and you can run it: it is the bundled `vulnerable_math` fixture. See [the benchmark](benchmark.md) for what the tool finds on synthetic graders with known properties.

```bash
pip install hackfloor
git clone --depth 1 https://github.com/ranjeetds/hackfloor.git && cd hackfloor
hackfloor scan fixtures/rlvr/vulnerable_math
```

| Page | What it covers |
|---|---|
| [Quickstart](quickstart.md) | install, first scan, reading the output |
| [Concepts in plain words](concepts.md) | every term defined once, and how a finding is decided |
| [Adapters](adapters.md) | supported targets: reward functions, task directories, verifiers, OpenEnv and more |
| [CI](ci.md) | the GitHub Action, the pre-commit hook and the pytest plugin |
| [Bundled fixtures](fixtures.md) | the vulnerable and fixed teaching environments and their results |
| [Synthetic-grader benchmark](benchmark.md) | 104 scans of graders with known properties, the script and raw results |
| [Probes](probes.md) | every built-in probe, its control, and what is not covered yet |
| [Integrity card](integrity-card.md) | the JSON format, check ids, levels |
| [Statistics](statistics.md) | calibration, decisions, severity, gameability |
| [Threat model](threat-model.md) | what hackfloor does and does not protect against, and responsible use |
| [Background](background.md) | the research behind the probes and OpenEnv RFC 008 |
| [How it compares](comparison.md) | envdoctor, rlgate, gradecheck, nudi, BenchJack, OpenEnv validation and paid audits |
| [Roadmap](roadmap.md) | what is released and what is planned |
