#!/usr/bin/env bash
# Run from the repo root with one wheel in dist/.
set -euo pipefail
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
python -m venv "$temp/venv"
source "$temp/venv/bin/activate"
python -m pip install --quiet dist/*.whl
python -m pip check
cd "$temp"
unset PYTHONPATH
hackfloor version
hackfloor probes
hackfloor demo
hackfloor demo --out proof
python - <<'PY'
import json
from importlib.metadata import version
from pathlib import Path
import hackfloor
from hackfloor.card import card_schema

assert version("hackfloor") == hackfloor.__version__
assert card_schema()["type"] == "object"
for name, verdict in (("before", "VULNERABLE"), ("after", "RESISTED")):
    card = json.loads(Path(f"proof/{name}.json").read_text())
    assert card["verdict"] == verdict and verdict in Path(f"proof/{name}.html").read_text()
PY
