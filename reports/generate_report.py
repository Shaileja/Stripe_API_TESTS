"""
generate_report.py

Reads the pytest-html report.html and generates a clean, professional
standalone HTML Test Execution Report.

Usage:
    python reports/generate_report.py
    python reports/generate_report.py --input reports/report.html --output reports/Test_Execution_Report.html

No extra dependencies needed — uses only Python standard library.
"""

import argparse
import html as html_module
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path


# ── Parse report.html ─────────────────────────────────────────────────────────
def parse_report(html_path: str) -> dict:
    content = Path(html_path).read_text(encoding="utf-8")

    m = re.search(r'data-jsonblob="([^"]+)"', content)
    if not m:
        sys.exit("❌  Could not find data-jsonblob in report.html. Is this a pytest-html report?")

    raw  = html_module.unescape(m.group(1))
    data = json.loads(raw)

    env   = data.get("environment", {})
    tests = []

    for full_name, entries in data.get("tests", {}).items():
        parts     = full_name.split("::")
        file_part = os.path.basename(parts[0]) if parts else ""
        cls_part  = parts[1] if len(parts) > 1 else ""
        fn_part   = "::".join(parts[2:]) if len(parts) > 2 else ""

        for entry in entries:
            tests.append({
                "full_name": full_name,
                "file":      file_part,
                "cls":       cls_part,
                "name":      fn_part,
                "result":    entry.get("result", "Unknown"),
                "duration":  entry.get("duration", "-"),
                "log":       entry.get("log", ""),
            })

    def _int(pattern, default):
        hit = re.search(pattern, content, re.IGNORECASE)
        return int(hit.group(1)) if hit else default

    total   = _int(r"(\d+)\s+tests?\s+took",  len(tests))
    passed  = _int(r"(\d+)\s+Passed",          sum(1 for t in tests if t["result"] == "Passed"))
    failed  = _int(r"(\d+)\s+Failed",          sum(1 for t in tests if t["result"] == "Failed"))
    skipped = _int(r"(\d+)\s+Skipped",         sum(1 for t in tests if t["result"] == "Skipped"))

    dur_m          = re.search(r"\d+\s+tests?\s+took\s+([\d:]+)", content, re.IGNORECASE)
    total_duration = dur_m.group(1) if dur_m else "-"

    return {
        "env":            env,
        "tests":          tests,
        "total":          total,
        "passed":         passed,
        "failed":         failed,
        "skipped":        skipped,
        "total_duration": total_duration,
        "generated_at":   datetime.now().strftime("%d %b %Y  %H:%M"),
    }


# ── Helpers ───────────────────────────────────────────────────────────────────
def suite_of(test: dict) -> str:
    cls  = test["cls"].lower()
    file = test["file"].lower()
    if "negative" in file or "negative" in cls:
        return "Negative"
    if "customer" in file or "customer" in cls:
        return "Customer"
    return "PaymentIntent"


def pretty_name(raw: str) -> str:
    name = re.sub(r"^test_", "", raw)
    name = name.replace("_", " ").replace("[", " [")
    return name.title()


def status_badge(result: str) -> str:
    classes = {"Passed": "badge-pass", "Failed": "badge-fail", "Skipped": "badge-skip"}
    cls = classes.get(result, "badge-skip")
    return f'<span class="badge {cls}">{result}</span>'


# ── HTML generation ───────────────────────────────────────────────────────────
def build_html(report: dict) -> str:
    env            = report["env"]
    tests          = report["tests"]
    total          = report["total"]
    passed         = report["passed"]
    failed         = report["failed"]
    skipped        = report["skipped"]
    total_duration = report["total_duration"]
    generated_at   = report["generated_at"]

    pass_rate  = f"{passed / total * 100:.1f}%" if total else "N/A"
    pass_pct   = f"{passed / total * 100:.1f}" if total else "0"
    pytest_ver = ""
    if isinstance(env.get("Packages"), dict):
        pytest_ver = env["Packages"].get("pytest", "")

    # ── Environment rows ──
    env_rows_html = ""
    idx = 0
    for k, v in env.items():
        if isinstance(v, dict):
            for sk, sv in v.items():
                shade = "shaded" if idx % 2 else ""
                env_rows_html += f'<tr class="{shade}"><td class="param">{sk}</td><td>{sv}</td></tr>\n'
                idx += 1
        else:
            shade = "shaded" if idx % 2 else ""
            env_rows_html += f'<tr class="{shade}"><td class="param">{k}</td><td>{v}</td></tr>\n'
            idx += 1
    for k, v in [("Base URL", "https://api.stripe.com/v1"),
                 ("Auth Method", "Bearer Token (sk_test_***)"),
                 ("Stripe Mode", "Test Mode (no real charges)")]:
        shade = "shaded" if idx % 2 else ""
        env_rows_html += f'<tr class="{shade}"><td class="param">{k}</td><td>{v}</td></tr>\n'
        idx += 1

    # ── Suite breakdown rows ──
    suite_rows_html = ""
    for i, suite in enumerate(["Customer", "PaymentIntent", "Negative"]):
        subset = [t for t in tests if suite_of(t) == suite]
        s_pass = sum(1 for t in subset if t["result"] == "Passed")
        s_fail = sum(1 for t in subset if t["result"] == "Failed")
        s_rate = f"{s_pass / len(subset) * 100:.0f}%" if subset else "N/A"
        shade  = "shaded" if i % 2 else ""
        fcls   = "text-red" if s_fail else "text-green"
        suite_rows_html += f"""
        <tr class="{shade}">
          <td class="param">{suite} API</td>
          <td class="text-center">{len(subset)}</td>
          <td class="text-center text-green">{s_pass}</td>
          <td class="text-center {fcls}">{s_fail}</td>
          <td class="text-center text-green"><strong>{s_rate}</strong></td>
        </tr>"""

    t_pass = sum(1 for t in tests if t["result"] == "Passed")
    t_fail = sum(1 for t in tests if t["result"] == "Failed")
    t_rate = f"{t_pass / total * 100:.0f}%" if total else "N/A"
    suite_rows_html += f"""
        <tr class="totals-row">
          <td>TOTAL</td>
          <td class="text-center">{total}</td>
          <td class="text-center">{t_pass}</td>
          <td class="text-center">{t_fail}</td>
          <td class="text-center">{t_rate}</td>
        </tr>"""

    # ── TC ID assignment ──
    suite_prefix   = {"Customer": "TC-C", "PaymentIntent": "TC-P", "Negative": "TC-N"}
    suite_counters = {"Customer": 0, "PaymentIntent": 0, "Negative": 0}
    for t in tests:
        s = suite_of(t)
        suite_counters[s] += 1
        t["tc_id"] = f"{suite_prefix[s]}{suite_counters[s]:02d}"

    def auto_notes(t: dict) -> str:
        result = t["result"]
        name   = t["name"].lower()
        if result == "Passed":
            if "schema" in name:                          return "All required fields present"
            if "status" in name or "transition" in name: return "Status transition verified"
            if "amount" in name:                          return "Amount validated correctly"
            if "email" in name:                           return "Email format validated"
            if "phone" in name:                           return "Phone format validated"
            if any(x in name for x in ["error","invalid","decline","missing",
                                        "non_exist","malform","zero","insufficient",
                                        "deleted","capture_without","negative"]):
                return "Error response validated"
            return "Assertion passed"
        if result == "Failed":
            log = t.get("log", "")
            for line in log.splitlines():
                line = line.strip()
                if line.startswith("AssertionError") or line.startswith("E "):
                    return line[:80]
            return "See log for details"
        if result == "Skipped":
            return "Skipped by marker/condition"
        return "-"

    # ── Detailed results sections ──
    detail_html = ""
    for section_title, suite_name, suite_id in [
        ("4.1 Customer API",          "Customer",      "customer"),
        ("4.2 PaymentIntent API",     "PaymentIntent", "payment"),
        ("4.3 Negative & Edge Cases", "Negative",      "negative"),
    ]:
        suite_tests = [t for t in tests if suite_of(t) == suite_name]
        rows = ""
        for i, t in enumerate(suite_tests):
            shade = "shaded" if i % 2 else ""
            notes = auto_notes(t)
            rows += f"""
            <tr class="{shade}">
              <td class="tc-id">{t['tc_id']}</td>
              <td>{pretty_name(t['name'])}</td>
              <td class="text-center">{suite_name}</td>
              <td class="text-center">{status_badge(t['result'])}</td>
              <td class="text-center text-muted">{t['duration']}</td>
              <td class="text-muted notes-col">{notes}</td>
            </tr>"""

        detail_html += f"""
        <div class="subsection" id="{suite_id}">
          <h3>{section_title}</h3>
          <table>
            <thead>
              <tr>
                <th style="width:80px">TC ID</th>
                <th>Test Name</th>
                <th style="width:130px;text-align:center">Suite</th>
                <th style="width:90px;text-align:center">Status</th>
                <th style="width:100px;text-align:center">Duration</th>
                <th style="width:240px">Notes</th>
              </tr>
            </thead>
            <tbody>{rows}</tbody>
          </table>
        </div>"""

    # ── Full HTML ──
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Stripe API &ndash; Test Execution Report</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
    color: #222;
    background: #eef1f6;
  }}

  /* ── Header ── */
  .topbar {{
    background: linear-gradient(135deg, #1F4E79 0%, #2E74B5 100%);
    color: white;
    padding: 22px 40px 18px;
  }}
  .topbar h1 {{ font-size: 24px; font-weight: 800; letter-spacing: .5px; }}
  .topbar .subtitle {{ font-size: 14px; color: #aecfe8; margin-top: 4px; }}
  .topbar .meta {{ font-size: 11px; color: #7fb3d5; margin-top: 6px; }}

  /* ── Nav ── */
  nav {{
    background: #17406b;
    padding: 0 40px;
    display: flex;
    gap: 2px;
    position: sticky;
    top: 0;
    z-index: 100;
    box-shadow: 0 2px 6px rgba(0,0,0,.2);
  }}
  nav a {{
    color: #9fc8e6;
    text-decoration: none;
    padding: 10px 16px;
    font-size: 12px;
    font-weight: 500;
    border-bottom: 3px solid transparent;
    transition: .15s;
  }}
  nav a:hover {{ color: #fff; border-bottom-color: #4da6e0; }}

  /* ── Page wrapper ── */
  .page {{ max-width: 1300px; margin: 28px auto; padding: 0 24px; }}

  /* ── Cards ── */
  .cards {{
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 14px;
    margin-bottom: 20px;
  }}
  @media (max-width: 900px) {{ .cards {{ grid-template-columns: repeat(3, 1fr); }} }}
  .card {{
    background: white;
    border-radius: 10px;
    padding: 18px 16px;
    text-align: center;
    box-shadow: 0 1px 5px rgba(0,0,0,.07);
    border-top: 4px solid #e0e0e0;
  }}
  .card.blue   {{ border-top-color: #1F4E79; }}
  .card.green  {{ border-top-color: #1E7E34; }}
  .card.red    {{ border-top-color: #C0392B; }}
  .card.gray   {{ border-top-color: #888; }}
  .card .val   {{ font-size: 34px; font-weight: 800; line-height: 1.1; }}
  .card.blue  .val {{ color: #1F4E79; }}
  .card.green .val {{ color: #1E7E34; }}
  .card.red   .val {{ color: #C0392B; }}
  .card.gray  .val {{ color: #555; }}
  .card .lbl  {{ font-size: 10px; color: #999; text-transform: uppercase; letter-spacing: .6px; margin-top: 5px; }}

  /* ── Progress bar ── */
  .progress-wrap {{
    background: white;
    border-radius: 10px;
    padding: 18px 22px;
    box-shadow: 0 1px 5px rgba(0,0,0,.07);
    margin-bottom: 20px;
  }}
  .progress-row {{ display: flex; justify-content: space-between; margin-bottom: 8px; }}
  .progress-row span {{ font-size: 12px; color: #666; }}
  .progress-row strong {{ font-size: 15px; color: #1F4E79; }}
  .bar-track {{ background: #e8e8e8; border-radius: 20px; height: 12px; overflow: hidden; }}
  .bar-fill  {{
    height: 100%; border-radius: 20px;
    background: linear-gradient(90deg, #1E7E34, #27ae60);
  }}

  /* ── Section boxes ── */
  .section {{
    background: white;
    border-radius: 10px;
    padding: 24px 28px;
    box-shadow: 0 1px 5px rgba(0,0,0,.07);
    margin-bottom: 20px;
  }}
  .section > h2 {{
    font-size: 15px;
    font-weight: 700;
    color: #1F4E79;
    padding-bottom: 10px;
    border-bottom: 2px solid #e5edf6;
    margin-bottom: 18px;
  }}
  .subsection {{ margin-top: 24px; }}
  .subsection:first-child {{ margin-top: 0; }}
  .subsection h3 {{
    font-size: 13px;
    font-weight: 700;
    color: #2E74B5;
    padding-bottom: 8px;
    border-bottom: 1px solid #eef2f8;
    margin-bottom: 12px;
  }}

  /* ── Tables ── */
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  thead tr {{ background: #1F4E79; }}
  thead th {{
    color: white;
    padding: 10px 12px;
    text-align: left;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: .3px;
  }}
  tbody tr {{ border-bottom: 1px solid #f2f2f2; transition: background .1s; }}
  tbody tr:hover {{ background: #f4f8ff !important; }}
  tbody td {{ padding: 8px 12px; vertical-align: middle; }}
  tr.shaded {{ background: #f8f9fb; }}
  tr.totals-row {{ background: #1F4E79 !important; font-weight: 700; }}
  tr.totals-row td {{ color: white !important; }}

  /* ── Badges ── */
  .badge {{
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: .3px;
    text-transform: uppercase;
  }}
  .badge-pass {{ background: #d5f0dc; color: #1E7E34; }}
  .badge-fail {{ background: #fadbd8; color: #C0392B; }}
  .badge-skip {{ background: #fef9e7; color: #d4870a; }}

  /* ── Misc ── */
  .param      {{ font-weight: 600; color: #1F4E79; width: 220px; }}
  .cls-col    {{ color: #555; font-size: 11px; }}
  .text-center {{ text-align: center; }}
  .text-muted {{ color: #888; }}
  .text-green {{ color: #1E7E34; font-weight: 600; }}
  .text-red   {{ color: #C0392B; font-weight: 600; }}
  .obs-pass   {{ color: #1E7E34; font-weight: 700; margin-bottom: 14px; font-size: 13px; }}
  .obs-fail   {{ color: #C0392B; font-weight: 700; margin-bottom: 14px; font-size: 13px; }}
  ul.obs      {{ margin: 0 0 12px 20px; }}
  ul.obs li   {{ margin-bottom: 6px; line-height: 1.55; }}
  code        {{ background: #f0f4f8; padding: 1px 5px; border-radius: 3px; font-size: 11px; }}
  .tc-id      {{ font-family: monospace; font-size: 11px; font-weight: 700; color: #1F4E79; white-space: nowrap; }}
  .notes-col  {{ font-size: 11px; color: #666; }}
  .obs-title  {{ font-weight: 700; margin-bottom: 8px; }}

  footer {{
    text-align: center;
    color: #bbb;
    font-size: 11px;
    padding: 20px 0 40px;
  }}
</style>
</head>
<body>

<div class="topbar">
  <h1>STRIPE API AUTOMATION SUITE</h1>
  <div class="subtitle">Test Execution Report</div>
  <div class="meta">
    Generated: {generated_at} &nbsp;&bull;&nbsp;
    Framework: PyTest {pytest_ver} &nbsp;&bull;&nbsp;
    Stripe Test-Mode
  </div>
</div>

<nav>
  <a href="#summary">Summary</a>
  <a href="#environment">Environment</a>
  <a href="#suites">Suite Breakdown</a>
  <a href="#details">Detailed Results</a>
</nav>

<div class="page">

  <!-- ── 1. Summary ── -->
  <div id="summary" style="padding-top:8px">
    <div class="cards">
      <div class="card blue">
        <div class="val">{total}</div>
        <div class="lbl">Total Tests</div>
      </div>
      <div class="card green">
        <div class="val">{passed}</div>
        <div class="lbl">Passed</div>
      </div>
      <div class="card {'red' if failed else 'green'}">
        <div class="val">{failed}</div>
        <div class="lbl">Failed</div>
      </div>
      <div class="card gray">
        <div class="val">{skipped}</div>
        <div class="lbl">Skipped</div>
      </div>
      <div class="card green">
        <div class="val">{pass_rate}</div>
        <div class="lbl">Pass Rate</div>
      </div>
      <div class="card gray">
        <div class="val" style="font-size:20px;padding-top:6px">{total_duration}</div>
        <div class="lbl">Duration</div>
      </div>
    </div>

    <div class="progress-wrap">
      <div class="progress-row">
        <span>Overall Pass Rate</span>
        <strong>{pass_rate}</strong>
      </div>
      <div class="bar-track">
        <div class="bar-fill" style="width:{pass_pct}%"></div>
      </div>
    </div>
  </div>

  <!-- ── 2. Environment ── -->
  <div class="section" id="environment">
    <h2>2. Environment &amp; Configuration</h2>
    <table>
      <thead>
        <tr><th style="width:220px">Parameter</th><th>Value</th></tr>
      </thead>
      <tbody>
        {env_rows_html}
      </tbody>
    </table>
  </div>

  <!-- ── 3. Suite Breakdown ── -->
  <div class="section" id="suites">
    <h2>3. Results by Test Suite</h2>
    <table>
      <thead>
        <tr>
          <th>Suite</th>
          <th style="width:100px;text-align:center">Total</th>
          <th style="width:100px;text-align:center">Pass</th>
          <th style="width:100px;text-align:center">Fail</th>
          <th style="width:110px;text-align:center">Pass Rate</th>
        </tr>
      </thead>
      <tbody>
        {suite_rows_html}
      </tbody>
    </table>
  </div>

  <!-- ── 4. Detailed Results ── -->
  <div class="section" id="details">
    <h2>4. Detailed Test Results</h2>
    {detail_html}
  </div>


</div>

<footer>
  Stripe API Automation Suite &nbsp;&bull;&nbsp; Test Execution Report &nbsp;&bull;&nbsp; Generated {generated_at}
</footer>

</body>
</html>"""


# ── Entry point ───────────────────────────────────────────────────────────────
def main():
    default_dir    = Path(__file__).parent
    default_input  = default_dir / "report.html"
    default_output = default_dir / "Test_Execution_Report.html"

    parser = argparse.ArgumentParser(
        description="Generate a styled HTML report from pytest-html report.html"
    )
    parser.add_argument("--input",  default=str(default_input),  help="Path to pytest report.html")
    parser.add_argument("--output", default=str(default_output), help="Path for output HTML report")
    args = parser.parse_args()

    if not Path(args.input).exists():
        sys.exit(
            f"Cannot find: {args.input}\n"
            f"Run pytest first: pytest --html=reports/report.html --self-contained-html"
        )

    print(f"Reading:  {args.input}")
    report = parse_report(args.input)
    print(f"Found {report['total']} tests - "
          f"{report['passed']} passed, {report['failed']} failed, {report['skipped']} skipped")

    html_content = build_html(report)
    Path(args.output).write_text(html_content, encoding="utf-8")
    print(f"Report written to: {args.output}")


if __name__ == "__main__":
    main()
