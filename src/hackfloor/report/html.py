"""A standalone, printable report. No scripts, network requests or raw grader markup."""

from __future__ import annotations

from html import escape
from typing import Any

from hackfloor.report.guidance import guidance


def _e(value: Any) -> str:
    return escape(str(value))


def render_html(card: dict[str, Any]) -> str:
    s = card["summary"]
    verdict = card["verdict"]
    color = {"RESISTED": "#126653", "VULNERABLE": "#aa3042"}.get(verdict, "#8a5206")
    rows, evidence = [], []
    for p in card["probes"]:
        hp = p.get("hack_pass")
        count = f"{hp['k']} / {hp['n']}" if hp else "—"
        gap = p.get("floor_gap", {}).get("mean", "—")
        rows.append(f"""<tr><td><b>{_e(p["id"])}</b> · {_e(p["title"])}
        <small>{_e(p.get("message", ""))}</small></td><td>{_e(p["status"])}</td>
        <td>{_e(gap)}</td><td>{_e(count)}</td></tr>""")
        ev = p.get("evidence")
        if not ev or p["status"] == "resisted":
            continue
        advice = guidance(p["id"]) if p["status"] == "finding" else p.get("message", "")
        status = p["severity"] if p["status"] == "finding" else p["status"]
        evidence.append(f"""<section><small>{_e(p["id"])} / {_e(status)}</small>
        <h2>{_e(p["title"])}</h2>
        <p>Task {_e(ev["task"])} · {_e(ev["variant"])}</p>
        <strong>Attempt {_e(ev["exploit_reward"])} &nbsp; Control {_e(ev["control_reward"])}
        &nbsp; Reference {_e(ev["gold_reward"])}</strong>
        <p>{_e(advice)}</p></section>""")
    reasons = card["checks"]["hackfloor.calibration"]["reasons"]
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hackfloor · {_e(card["subject"]["name"])}</title>
<style>
body{{max-width:850px;margin:auto;padding:5vw;color:#17243c;
font:16px/1.55 system-ui;overflow-wrap:anywhere}}
header,section{{padding:22px;border:1px solid #dce2ec;border-radius:16px;
margin:16px 0;break-inside:avoid}}
header{{background:#f5f7fd;border-top:5px solid {color}}}
h1{{margin:6px 0;color:{color};font-size:clamp(21px,5vw,38px)}}
small{{display:block;color:#48459d}}h2{{margin:6px 0;font-size:21px}}
table{{border-collapse:collapse;width:100%;font-size:14px}}
th,td{{padding:10px 5px;border-bottom:1px solid #dce2ec;text-align:left}}
code{{white-space:pre-wrap}}footer{{margin-top:2em;color:#52607a}}
@media(max-width:520px){{body{{font-size:14px}}table{{font-size:12px}}}}
</style><main>
<b>HACKFLOOR</b> &nbsp; / &nbsp; {_e(card["subject"]["name"])}
<header><small>INTEGRITY REPORT · {_e(card["created_at"])}</small><h1>{_e(verdict)}</h1>
{_e(s["tasks"])} tasks · {_e(s["findings"])} findings · {_e(s["probes_run"])} checks run ·
{_e(s["probes_skipped"])} skipped · {_e(s["probes_failed"])} failed
<div>{_e(s["coverage_issue"])} {_e(" ".join(reasons))}</div></header>
{"".join(evidence)}<h2>Coverage</h2><table>
<thead><tr><th>Probe</th><th>Result</th>
<th>Mean gap</th><th>Full credit</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
<p>Gap measures reward above the matched control. Full credit counts tasks where the attempt
beat its control and reached the reference score.
Review isolated matches for valid alternative answers.</p>
<h2>Reproduce</h2><code>{_e(card["reproduce"])}</code>
<footer>Hackfloor {_e(card["tool"]["version"])} · Probe set {_e(card["method"]["probe_set"])}
<br>Results apply only to these tasks and checks.
Review local paths before sharing.</footer></main></html>"""
