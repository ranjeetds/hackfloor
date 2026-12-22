"""Build site evidence with the same experiment that ships in the wheel."""

import json
import os
from pathlib import Path

from mkdocs.structure.files import File

from hackfloor import __version__
from hackfloor.demo import experiment
from hackfloor.report.html import render_html

BENCH = Path(__file__).resolve().parents[1] / "benchmarks/synthetic/results"


def on_files(files, config):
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
