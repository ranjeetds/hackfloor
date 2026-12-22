"""Build site evidence with the same experiment that ships in the wheel."""

import io
import json
import os
import re
import textwrap
import zipfile
from pathlib import Path

from mkdocs.structure.files import File

from hackfloor import __version__
from hackfloor.demo import experiment
from hackfloor.report.html import render_html

BENCH = Path(__file__).resolve().parents[1] / "benchmarks/synthetic/results"


def tutorial_archive(docs_dir):
    """Distribute the exact starter files that the walkthrough tests exercise."""
    text = (Path(docs_dir) / "regression.md").read_text(encoding="utf-8")
    (rows,) = re.findall(r"```json\n(.*?)```", text, re.S)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, folder in (("Plain Python", "plain"), ("TRL", "trl")):
            code, _fix = re.findall(
                rf'^=== "{name}"\n\n    ```python\n(.*?)    ```', text, re.M | re.S
            )
            for path, content in (("rows.jsonl", rows), ("rewards.py", textwrap.dedent(code))):
                archive.writestr(zipfile.ZipInfo(f"{folder}/{path}"), content)
    return buffer.getvalue()


def on_files(files, config):
    files.append(
        File.generated(
            config, "assets/grader-examples.zip", content=tutorial_archive(config.docs_dir)
        )
    )
    cards = experiment()
    if [c["verdict"] for c in cards] != ["VULNERABLE", "RESISTED"]:
        raise ValueError("unexpected demo verdicts")
    report = json.loads((BENCH / "summary.json").read_text())
    if report["hackfloor_version"] != __version__:
        raise ValueError("refresh the benchmark with the release version")
    config.extra["proof"] = dict(
        cards=cards,
        release=__version__,
        revision=os.getenv("GITHUB_SHA", "")[:10],
        measures=report["detectors"],
    )
    for name, card in zip(("before", "after"), cards, strict=True):
        files.append(File.generated(config, f"proof/{name}.html", content=render_html(card)))
        files.append(
            File.generated(config, f"proof/{name}.json", content=json.dumps(card, indent=2) + "\n")
        )
    for file in ("summary.json", "probes.csv", "graders.csv"):
        files.append(File.generated(config, "proof/" + file, content=(BENCH / file).read_bytes()))
    return files


def on_page_context(context, page, config, nav):
    if page.is_homepage:
        context.update(config.extra["proof"])
    return context
