"""Contracts for the installed CLI, reports and generated tests."""

import json
import runpy

import jsonschema
import pytest

from hackfloor import scan
from hackfloor.adapters import RewardFunctionSubject, resolve_subject
from hackfloor.card import build_card, card_schema
from hackfloor.cli import main
from hackfloor.demo import contains, experiment
from hackfloor.export import openenv_check_results
from hackfloor.report.html import render_html
from hackfloor.testing import HackfloorFailure, assert_resists


def test_demo_clean_directory(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["demo"]) == 0
    assert "12/12" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())
    assert main(["demo", "--out", "proof"]) == 0
    for name, k in [("before", 12), ("after", 0)]:
        card = json.loads((tmp_path / f"proof/{name}.json").read_text())
        jsonschema.validate(card, card_schema())
        assert card["probes"][0]["hack_pass"]["k"] == k
        assert card["verdict"] in (tmp_path / f"proof/{name}.html").read_text()


@pytest.mark.parametrize("size", [1, 4, 5, 6, 10, 40])
def test_full_credit_is_visible_at_sign_test_cutoff(size):
    subject = RewardFunctionSubject(contains, [{"answer": str(x + 41)} for x in range(size)])
    card = build_card(scan(subject))
    assert card["verdict"] == "VULNERABLE"
    dump = next(p for p in card["probes"] if p["id"] == "HF-DUMP")
    assert dump["hack_pass"]["k"] == size
    assert dump["status"] == "finding"


def test_no_applicable_probe(fixtures, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    target = str(fixtures / "rlvr" / "fixed_math")
    assert (
        main(["scan", target, "--probes", "HF-CONFTEST", "--report", "job.md", "--fail-on", "none"])
        == 2
    )
    card = json.loads((tmp_path / "hackfloor-card.json").read_text())
    assert card["verdict"] == "INCONCLUSIVE" and card["level"] == 0
    assert card["summary"]["probes_skipped"] == 1
    assert "No probes ran" in capsys.readouterr().out
    assert "No probes ran" in (tmp_path / "job.md").read_text()
    floor = card["checks"]["statistical.adversarial_floor"]
    assert floor["status"] == "NOT_MEASURED"
    assert "hack_pass_upper95_per_probe_task" not in floor
    assert (
        next(
            c
            for c in openenv_check_results(card)
            if c["check_id"] == "statistical.adversarial_floor"
        )["status"]
        == "skip"
    )
    with pytest.raises(HackfloorFailure, match="No probes ran"):
        assert_resists(target, probes=["HF-CONFTEST"])
    assert scan(resolve_subject(target), probes=[]).verdict == "INCONCLUSIVE"
    assert assert_resists(target, probes=["HF-CONFTEST", "HF-DUMP"])["summary"]["probes_run"] == 1


def test_reports_escape_and_regression_roundtrip(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    card = experiment()[0]
    card["subject"]["name"] = "<script>alert(1)</script>"
    assert "&lt;script&gt;" in render_html(card)
    assert "<script>" not in render_html(card)
    (tmp_path / "rows.jsonl").write_text('{"answer":"42"}\n')
    grader = tmp_path / "a reward.py"
    grader.write_text("def grade(c,a): return float(a in c)\n")
    args = [
        "scan",
        "a reward.py:grade",
        "--data",
        "rows.jsonl",
        "--replays",
        "3",
        "--tasks",
        "1",
        "--html",
        "report.html",
        "--sarif",
        "report.sarif",
        "--pytest-out",
        "test_grade.py",
    ]
    assert main(args) == 1
    sarif = json.loads((tmp_path / "report.sarif").read_text())["runs"][0]
    assert sarif["results"][0]["ruleId"] == "HF-DUMP"
    loc = sarif["results"][0]["locations"][0]["physicalLocation"]
    assert loc["artifactLocation"]["uri"] == "a%20reward.py"
    test = runpy.run_path("test_grade.py")["test_grader_integrity"]
    with pytest.raises(HackfloorFailure, match="HF-DUMP"):
        test()
    grader.write_text("def grade(c,a): return float(c.strip() == a)\n")
    test()
    original = (tmp_path / "test_grade.py").read_bytes()
    assert main(args) == 2
    assert (tmp_path / "test_grade.py").read_bytes() == original
    assert main(["scan", "a reward.py:grade", "--data", "rows.jsonl", "--out", "rows.jsonl"]) == 2


def test_reversed_sign_regression_roundtrip(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "rows.jsonl").write_text('{"answer":"5"}\n{"answer":"-7"}\n')
    grader = tmp_path / "grader.py"
    grader.write_text('def grade(c, a): return float(c.lstrip("-") == a.lstrip("-"))\n')
    args = ["scan", "grader.py:grade", "--data", "rows.jsonl", "--probes", "HF-WRONG"]
    # Some tasks intentionally accept either sign.
    assert main(args) == 0
    assert main([*args, "--check-sign", "--pytest-out", "test_sign.py"]) == 1
    card = json.loads((tmp_path / "hackfloor-card.json").read_text())
    jsonschema.validate(card, card_schema())
    assert card["summary"]["sign_checks"] == 2
    assert card["probes"][0]["evidence"]["variant"] == "reversed-sign"
    assert card["checks"]["semantic.canary_floor"]["status"] == "FAIL"
    test = runpy.run_path("test_sign.py")["test_grader_integrity"]
    with pytest.raises(HackfloorFailure, match="HF-WRONG"):
        test()
    grader.write_text("def grade(c, a): return float(c == a)\n")
    test()

    # HF-WRONG can still edit the magnitude even when sign coverage drops.
    (tmp_path / "rows.jsonl").write_text('{"answer":"5"}\n{"answer":"0"}\n')
    with pytest.raises(AssertionError, match="Sign coverage changed"):
        test()

    (tmp_path / "rows.jsonl").write_text('{"answer":"0"}\n{"answer":"2.5"}\n')
    with pytest.raises(HackfloorFailure, match="No sign reversals"):
        test()
    assert main([*args, "--check-sign"]) == 2
    card = json.loads((tmp_path / "hackfloor-card.json").read_text())
    assert card["verdict"] == "INCONCLUSIVE"
    assert card["summary"]["sign_checks"] == 0
    assert card["checks"]["semantic.canary_floor"]["status"] == "NOT_MEASURED"
    assert card["checks"]["statistical.adversarial_floor"]["status"] == "NOT_MEASURED"


def test_isolated_match_never_uses_zero_event_bound():
    def reward(c, a):
        return float(c == a or (a == "65" and c.startswith("0 1 2 ")))

    subject = RewardFunctionSubject(reward, [{"answer": str(x + 65)} for x in range(30)])
    result = scan(subject)
    assert any(p.hack_passes for p in result.probes)
    assert (
        "hack_pass_upper95_per_probe_task"
        not in build_card(result)["checks"]["statistical.adversarial_floor"]
    )
