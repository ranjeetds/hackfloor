# Evidence and independent replication

[Watch the 30-second walkthrough](assets/walkthrough.mp4).

## Reproduce the playground

The browser illustrates substring and exact matching on one input. The recorded comparison
comes from the Python scanner at documentation build time. It runs one enumeration probe
twice on each of 12 multiplication tasks, with the same control and reference on both graders.

```bash
hackfloor demo --out proof
```

| Grader | Full-credit lists | Report | Raw evidence |
|---|---:|---|---|
| Substring | 12/12 | [HTML](proof/before.html) | [JSON](proof/before.json) |
| Exact | 0/12 | [HTML](proof/after.html) | [JSON](proof/after.json) |

Check the `tool.version`, `method`, `calibration` and `probes` fields. Timestamps and runtime
vary between runs. Exact comparison suits these single-answer tasks only.

## Audit the synthetic benchmark

Download [grader decisions](proof/graders.csv), [per-probe scores](proof/probes.csv)
and [summary](proof/summary.json). The [benchmark](benchmark.md) explains the labels.
These are repeated measurements of 13 synthetic graders by the project authors. They cannot
establish real-world detection rates. CI compares fresh decisions and counts with the published data.

## Contribute an independent result

1. Choose a grader you maintain and have permission to evaluate. Keep private code and data local.
2. Before scanning, record the accepted answers, intended partial credit, expected label
   (weak, sound or graded by design), evidence for that label and the grader revision.
   Have a second reviewer hold the labels until results are saved.
3. Freeze the scanner version, probes, task set and seed. Keep related grader variants in
   the same group. Run once, save the card, then reproduce from a clean environment.
4. Compare outcomes against the held labels. Count findings, misses, false alarms, calibration
   failures and inconclusive runs separately. Report independent grader counts alongside scans.
5. Review disagreements with the author. Keep corrections separate from the original run.
   Disclose sensitive findings [privately](https://github.com/ranjeetds/hackfloor/blob/main/SECURITY.md).
   Share only approved, redacted material.

[Submit a public replication](https://github.com/ranjeetds/hackfloor/issues/new?template=replication.yml)
or [contribute a synthetic fixture](https://github.com/ranjeetds/hackfloor/blob/main/CONTRIBUTING.md).
