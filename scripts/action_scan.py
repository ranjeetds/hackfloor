"""Run the composite Action with fresh per-invocation artifacts."""

import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path


def run() -> int:
    env = os.environ
    args = shlex.split(env["HF_ARGS"])
    reserved = {"--report", "--out", "--fail-on"}
    if any(arg.split("=")[0] in reserved for arg in args):
        raise SystemExit("Set card and fail-on via Action inputs. The Action owns --report.")
    with tempfile.TemporaryDirectory(dir=env["RUNNER_TEMP"]) as temp:
        report = Path(temp) / "report.md"
        card = Path(temp) / "card.json"
        result = subprocess.run(
            [
                "hackfloor",
                "scan",
                env["HF_TARGET"],
                *args,
                "--fail-on",
                env["HF_FAIL_ON"],
                "--out",
                str(card),
                "--report",
                str(report),
            ],
            check=False,
        )
        if not card.exists():
            return result.returncode or 2
        payload = json.loads(card.read_text(encoding="utf-8"))
        destination = Path(env["HF_CARD"])
        destination.parent.mkdir(parents=True, exist_ok=True)
        # Remove temporary runner paths from the evidence readers will replay.
        payload["reproduce"] = shlex.join(
            ["hackfloor", "scan", env["HF_TARGET"], *args, "--fail-on", env["HF_FAIL_ON"]]
        )
        destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        if report.exists():
            with Path(env["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as out:
                text = report.read_text(encoding="utf-8")
                out.write(text.partition("\nReproduce:\n")[0])
        with Path(env["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as out:
            print(f"verdict={payload['verdict']}", file=out)
            print(f"level={payload['level']}", file=out)
            print(f"findings={payload['summary']['findings']}", file=out)
            print(f"probes-run={payload['summary']['probes_run']}", file=out)
        return result.returncode


if __name__ == "__main__":
    sys.exit(run())
