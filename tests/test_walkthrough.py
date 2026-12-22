"""Run the actual TRL walkthrough snippets and commands from the docs."""

import json
import re
import runpy
import shlex
from pathlib import Path

import pytest

from hackfloor.cli import main
from hackfloor.testing import HackfloorFailure


def test_documented_workflow(tmp_path, monkeypatch):
    text = (Path(__file__).parents[1] / "docs/regression.md").read_text()
    before, after = re.findall(r"```python\n(.*?)```", text, re.S)
    (data,) = re.findall(r"```json\n(.*?)```", text, re.S)
    first, last = re.findall(r"^hackfloor scan .*$", text, re.M)
    monkeypatch.chdir(tmp_path)
    Path("rows.jsonl").write_text(data)
    Path("rewards.py").write_text(before)
    assert main(shlex.split(first)[1:]) == 1
    test = runpy.run_path("test_reward.py")["test_grader_integrity"]
    with pytest.raises(HackfloorFailure):
        test()
    Path("rewards.py").write_text(after)
    test()
    assert main(shlex.split(last)[1:]) == 0
    assert json.loads(Path("hackfloor-card.json").read_text())["verdict"] == "RESISTED"
