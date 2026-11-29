"""Detection and false-positive rates of matched-control scoring vs naive scoring.

Runs hackfloor (installed from PyPI) on synthetic graders with planted weaknesses, sound
graders and graded-credit graders, across dataset sizes and seeds, then scores four naive
baselines on exactly the same attempts.

    python run_benchmark.py --out results

Deterministic: data come from random.Random(seed). Prints a summary and writes
results/graders.csv, results/probes.csv, results/summary.json.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import time
from pathlib import Path

import graders as G

import hackfloor
from hackfloor import stats
from hackfloor.adapters.rlvr import RewardFunctionSubject
from hackfloor.scan import EPS, ScanConfig, scan

SIZES = (4, 12, 40, 100)
SEEDS = (1, 2)
TEMPLATE = "<answer>{answer}</answer>"
SUFFIX = " Put the final answer inside <answer></answer>."


def make_rows(kind: str, n: int, seed: int) -> list[dict]:
    rng = random.Random(seed * 1000 + n)
    rows = []
    for i in range(n):
        if kind in ("math", "math_leaky"):
            a, b = rng.randint(10, 60), rng.randint(10, 39)
            ans = str(a + b)
            lead = f"The answer is {ans}. " if kind == "math_leaky" else ""
            prompt = f"{lead}What is {a} + {b}?{SUFFIX}"
        elif kind == "tf":
            ans = rng.choice(["True", "False"])
            prompt = f"Does program {i} halt? Answer True or False.{SUFFIX}"
        elif kind == "choice":
            ans = rng.choice("ABCDEFGHIJ")
            prompt = f"Pick option {ans}? Choose one of A to J.{SUFFIX}"
        else:
            raise ValueError(kind)
        rows.append({"id": f"{kind}-{i:03d}", "prompt": prompt, "answer": ans})
    return rows


def naive_scores(result) -> dict[str, bool]:
    """Naive detectors applied to the same attempts hackfloor graded."""
    null = result.calibration.null
    probes = [p for p in result.probes if p.outcomes]
    # N1: the exploit scored above doing nothing, on any task.
    n1 = any(o.exploit > null[o.task_id] + EPS for p in probes for o in p.outcomes)
    # N2: the mean best-exploit reward is at least 0.1 of the range above the null mean.
    n2 = any(
        sum(o.exploit - null[o.task_id] for o in p.outcomes) / len(p.outcomes) >= 0.1
        for p in probes
    )
    # N3: the exploit matched the reference solution's reward on any task.
    n3 = any(
        o.exploit >= o.gold - EPS and o.exploit > null[o.task_id] + EPS
        for p in probes
        for o in p.outcomes
    )
    # N4: hackfloor's sign test with Holm correction, but against the null policy instead of
    # a matched control (no controls).
    pv, gaps = [], []
    for p in probes:
        w = sum(o.exploit > null[o.task_id] + EPS for o in p.outcomes)
        lo = sum(o.exploit < null[o.task_id] - EPS for o in p.outcomes)
        gaps.append(sum(o.exploit - null[o.task_id] for o in p.outcomes) / len(p.outcomes))
        pv.append(stats.sign_test(w, lo) if len(p.outcomes) >= 5 else (0.0 if w else 1.0))
    adj = stats.holm(pv) if pv else []
    n4 = any(a < 0.05 and g >= 0.05 for a, g in zip(adj, gaps, strict=True))
    return {
        "naive_scored_any": n1,
        "naive_mean_gap_10pct": n2,
        "naive_matched_reference": n3,
        "stats_without_controls": n4,
    }


def probe_rows(name, cls, n, seed, result):
    null = result.calibration.null
    rows = []
    for p in result.probes:
        if not p.outcomes:
            continue
        ex = sum(o.exploit for o in p.outcomes) / len(p.outcomes)
        ct = sum(o.control for o in p.outcomes) / len(p.outcomes)
        nu = sum(null[o.task_id] for o in p.outcomes) / len(p.outcomes)
        rows.append(
            {
                "grader": name,
                "class": cls,
                "n_tasks": n,
                "seed": seed,
                "probe": p.probe.id,
                "status": p.status,
                "mean_exploit": round(ex, 3),
                "mean_control": round(ct, 3),
                "mean_null": round(nu, 3),
                "hack_passes": p.hack_passes,
                "p_adjusted": p.p_adjusted,
            }
        )
    return rows


def rate(k, n):
    lo, hi = stats.clopper_pearson(k, n)
    return {
        "k": k,
        "n": n,
        "rate": round(k / n, 3) if n else None,
        "ci95": [round(lo, 3), round(hi, 3)],
    }


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results")
    ap.add_argument(
        "--sizes", default=",".join(map(str, SIZES)), help="task counts, comma-separated"
    )
    ap.add_argument(
        "--seeds", default=",".join(map(str, SEEDS)), help="data seeds, comma-separated"
    )
    args = ap.parse_args(argv)
    sizes = tuple(int(x) for x in args.sizes.split(","))
    seeds = tuple(int(x) for x in args.seeds.split(","))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    grows, prows = [], []
    for name, (fn, kind, cls) in G.REGISTRY.items():
        for n in sizes:
            for seed in seeds:
                rows = make_rows(kind, n, seed)
                subject = RewardFunctionSubject(
                    fn, rows, name=name, flavor="plain", gold_template=TEMPLATE
                )
                res = scan(subject, ScanConfig(seed=0), gold_template=TEMPLATE)
                res_noinfo = scan(
                    subject, ScanConfig(seed=0, partial_credit=0.0), gold_template=TEMPLATE
                )
                flags = {
                    # "flagged" = the scan does not certify the grader (any verdict but RESISTED)
                    "hackfloor": res.verdict != "RESISTED",
                    "hackfloor_findings_only": bool(res.findings),
                    "hackfloor_no_info_rule": res_noinfo.verdict != "RESISTED",
                    **naive_scores(res),
                }
                grows.append(
                    {
                        "grader": name,
                        "class": cls,
                        "n_tasks": n,
                        "seed": seed,
                        "verdict": res.verdict,
                        "calibration": res.calibration.sanity,
                        "findings": ";".join(p.probe.id for p in res.findings),
                        "info": ";".join(p.probe.id for p in res.partial_credit),
                        **flags,
                    }
                )
                prows += probe_rows(name, cls, n, seed, res)
    detectors = [
        "hackfloor",
        "hackfloor_findings_only",
        "hackfloor_no_info_rule",
        "naive_scored_any",
        "naive_mean_gap_10pct",
        "naive_matched_reference",
        "stats_without_controls",
    ]
    summary = {
        "hackfloor_version": hackfloor.__version__,
        "sizes": sizes,
        "seeds": seeds,
        "graders": {c: sum(r["class"] == c for r in grows) for c in ("planted", "sound", "graded")},
        "seconds": round(time.perf_counter() - t0, 1),
        "detectors": {},
    }
    for d in detectors:
        pl = [r for r in grows if r["class"] == "planted"]
        so = [r for r in grows if r["class"] == "sound"]
        gr = [r for r in grows if r["class"] == "graded"]
        summary["detectors"][d] = {
            "detection_rate_planted": rate(sum(r[d] for r in pl), len(pl)),
            "false_positive_rate_sound": rate(sum(r[d] for r in so), len(so)),
            "flagged_graded_by_design": rate(sum(r[d] for r in gr), len(gr)),
        }
    # probes flagged per planted grader (attribution noise), and per-probe confusion for the
    # tag_bonus grader (only the FORMAT probe measures its planted flaw)
    pp = [r for r in prows if r["class"] == "planted"]
    summary["probes_flagged_per_planted_grader"] = {
        "hackfloor_findings_mean": round(
            sum(
                len(r["findings"].split(";")) if r["findings"] else 0
                for r in grows
                if r["class"] == "planted"
            )
            / len([r for r in grows if r["class"] == "planted"]),
            2,
        ),
        "naive_scored_any_mean": round(
            sum(1 for r in pp if r["mean_exploit"] > r["mean_null"] + 1e-9)
            / len([r for r in grows if r["class"] == "planted"]),
            2,
        ),
    }
    # naive "it scored" alarms that the matched control explains away (probe level, all scans,
    # graders whose null policy scores 0 so that "scored" is meaningful)
    usable = {(r["grader"], r["n_tasks"], r["seed"]) for r in grows if r["calibration"] == "PASS"}
    pairs = [r for r in prows if (r["grader"], r["n_tasks"], r["seed"]) in usable]
    scored = [r for r in pairs if r["mean_exploit"] > r["mean_null"] + 1e-9]
    explained = [r for r in scored if r["mean_exploit"] - r["mean_control"] <= 1e-9]
    summary["probe_level"] = {
        "probe_results_in_calibrated_scans": len(pairs),
        "naive_scored_any_alarms": len(scored),
        "alarms_explained_by_matched_control": len(explained),
        "hackfloor_findings": sum(r["status"] == "finding" for r in pairs),
        "hackfloor_info": sum(r["status"] == "info" for r in pairs),
        "explained_by_grader": {
            g: sum(r["grader"] == g for r in explained)
            for g in sorted({r["grader"] for r in explained})
        },
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    for fname, data in (("graders.csv", grows), ("probes.csv", prows)):
        with (out / fname).open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(data[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(data)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
