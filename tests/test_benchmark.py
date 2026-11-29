"""The synthetic-grader benchmark runs and keeps its headline properties (one size, one seed)."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent / "benchmarks" / "synthetic"


def test_benchmark_smoke_run(tmp_path, monkeypatch, capsys):
    monkeypatch.syspath_prepend(str(BENCH))
    for name in ("graders", "run_benchmark"):
        sys.modules.pop(name, None)
    runner = importlib.import_module("run_benchmark")
    runner.main(["--out", str(tmp_path), "--sizes", "12", "--seeds", "1"])
    capsys.readouterr()
    summary = json.loads((tmp_path / "summary.json").read_text())
    assert summary["graders"] == {"planted": 7, "sound": 5, "graded": 1}
    hackfloor = summary["detectors"]["hackfloor"]
    assert hackfloor["detection_rate_planted"]["k"] == 7
    assert hackfloor["false_positive_rate_sound"]["k"] == 0
    assert hackfloor["flagged_graded_by_design"]["k"] == 0
    # the plain "scored above an empty answer" rule over-reports on the same attempts
    naive = summary["detectors"]["naive_scored_any"]
    assert naive["false_positive_rate_sound"]["k"] >= 1
    assert naive["flagged_graded_by_design"]["k"] == 1
