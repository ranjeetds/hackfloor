"""Compare fresh results to the published records, allowing platform roundoff."""

import csv
import json
import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "benchmarks/synthetic/results"


def check(directory: Path) -> None:
    def summary(root):
        data = json.loads((root / "summary.json").read_text())
        del data["seconds"]
        return data

    if summary(BASE) != summary(directory):
        raise SystemExit("benchmark summary changed")
    for name in ("graders.csv", "probes.csv"):
        with (BASE / name).open() as reference, (directory / name).open() as actual:
            for i, (left, right) in enumerate(
                zip(csv.reader(reference), csv.reader(actual), strict=True), 1
            ):
                for a, b in zip(left, right, strict=True):
                    if a == b:
                        continue
                    try:
                        if math.isclose(float(a), float(b), rel_tol=1e-9):
                            continue
                    except ValueError:
                        pass
                    raise SystemExit(f"{name}, row {i} expected {a!r}, got {b!r}")
    print("Benchmark decisions, rates and probe evidence match.")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
