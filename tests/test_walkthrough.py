"""Exercise both variants of the documented scan, exported test and wider rescan."""

import json
import re
import runpy
import shlex
import textwrap
from pathlib import Path

import pytest

from hackfloor.cli import FAIL_ON, _parser, main
from hackfloor.testing import HackfloorFailure

DOCS = Path(__file__).parents[1] / "docs"


@pytest.mark.parametrize("flavor", ["Plain Python", "TRL"])
def test_documented_workflow(tmp_path, monkeypatch, flavor):
    text = (DOCS / "regression.md").read_text()
    blocks = re.findall(rf'^=== "{flavor}"\n\n    ```\w+\n(.*?)    ```', text, re.M | re.S)
    before, first, after, last = map(textwrap.dedent, blocks)
    (data,) = re.findall(r"```json\n(.*?)```", text, re.S)
    monkeypatch.chdir(tmp_path)
    Path("rows.jsonl").write_text(data)
    Path("rewards.py").write_text(before)
    assert main(shlex.split(first)[1:]) == 1
    card = json.loads(Path("hackfloor-card.json").read_text())
    assert card["verdict"] == "VULNERABLE"
    assert card["probes"][0]["hack_pass"]["k"] == card["summary"]["tasks"] == 2
    assert Path("report.html").is_file()
    test = runpy.run_path("test_reward.py")["test_grader_integrity"]
    with pytest.raises(HackfloorFailure):
        test()
    Path("rewards.py").write_text(after)
    test()
    assert main(shlex.split(last)[1:]) == 0
    fixed = json.loads(Path("fixed.json").read_text())
    assert fixed["verdict"] == "RESISTED"
    assert fixed["summary"]["probes_run"] > 1
    assert Path("fixed.html").is_file()
    assert json.loads(Path("results.sarif").read_text())["version"] == "2.1.0"


def test_cli_reference_covers_scan_options(capsys):
    with pytest.raises(SystemExit) as result:
        _parser().parse_args(["scan", "--help"])
    assert result.value.code == 0
    reference = (DOCS / "cli.md").read_text()
    flags = set(re.findall(r"--[a-z-]+", capsys.readouterr().out)) - {"--help"}
    assert flags <= set(re.findall(r"--[a-z-]+", reference))
    assert all(f"`{level}`" in reference for level in FAIL_ON)


def test_verify_demo_cards(tmp_path, monkeypatch, capsys):
    text = (DOCS / "evidence.md").read_text()
    (snippet,) = re.findall(r"```python\n(.*?)```", text, re.S)
    monkeypatch.chdir(tmp_path)
    assert main(["demo", "--out", "proof"]) == 0
    script = Path("verify.py")
    script.write_text(snippet)
    runpy.run_path(str(script))
    output = capsys.readouterr().out
    assert "before VULNERABLE 12 of 12" in output
    assert "after RESISTED 0 of 12" in output
