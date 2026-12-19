import json
import os
from collections import Counter
from datetime import date
from pathlib import Path

from flask import Flask, render_template, request

from cleaning import SERVICES, clean
from metrics import BASELINE_DAYS, profile, totals

app = Flask(__name__)
rows, issues = clean(json.loads(Path(__file__).with_name("service-usage.json").read_text()))
end = date.fromisoformat(rows[-1]["date"])


@app.get("/")
def home():
    return render_template("index.html", services=SERVICES)


@app.get("/api/issues")
def audit():
    return dict(counts=Counter(i["type"] for i in issues), issues=issues)


@app.get("/api/usage")
def usage():
    name = request.args.get("service")
    if name and name not in SERVICES:
        return dict(error="Unknown service", allowed=SERVICES), 400
    data = [r for r in rows if not name or r["service"] == name]
    profiles = [profile(s, [r for r in data if r["service"] == s], end)
                for s in ([name] if name else SERVICES)]
    days = (end - date.fromisoformat(rows[0]["date"])).days + 1
    for p in profiles:
        if sum(r["service"] == p["service"] for r in data) < days:
            p["cost_incomplete"] = True
    summary = totals(data)
    summary["cost_incomplete"] = any(p["cost_incomplete"] for p in profiles)
    worst = max(profiles, key=lambda p: p["recent"]["p95_ms"] or 0)
    return dict(rows=data, services=profiles, kpi_service=worst["service"],
                start=rows[0]["date"], end=end.isoformat(), baseline_days=BASELINE_DAYS,
                **summary)


if __name__ == "__main__":
    if port := os.environ.get("PORT"):
        app.run(host="0.0.0.0", port=int(port))
    else:
        app.run()
