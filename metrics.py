from datetime import date, timedelta
from statistics import mean

BASELINE_DAYS = 14
RECENT_DAYS = 7
ERROR_RATIO = 1.5
ERROR_POINTS = 0.1
P95_RATIO = 1.3


def rate(rows):
    requests = sum(r["requests"] for r in rows)
    return 100 * sum(r["errors"] for r in rows) / requests if requests else None


def totals(rows):
    costs = [r["cost_usd"] for r in rows if r["cost_usd"] is not None]
    return dict(error_pct=rate(rows), requests=sum(r["requests"] for r in rows),
                errors=sum(r["errors"] for r in rows),
                cost_usd=round(sum(costs), 2) if costs else None,
                cost_incomplete=len(costs) != len(rows) or not rows)


def window(rows, days):
    samples = [r["p95_ms"] for r in rows if r["p95_ms"] is not None]
    minimum = (days + 1) // 2
    return dict(error_pct=rate(rows) if sum(r["requests"] > 0 for r in rows) >= minimum else None,
                p95_ms=mean(samples) if len(samples) >= minimum else None)


def profile(service, rows, end):
    start = end - timedelta(days=RECENT_DAYS - 1)
    base = start - timedelta(days=BASELINE_DAYS)
    daily = {date.fromisoformat(r["date"]): r for r in rows}
    recent = window([r for d, r in daily.items() if start <= d <= end], RECENT_DAYS)
    baseline = window([r for d, r in daily.items() if base <= d < start], BASELINE_DAYS)
    alerts = []
    for metric, label, ratio, delta in [
        ("error_pct", "Error spike", ERROR_RATIO, ERROR_POINTS),
        ("p95_ms", "Latency spike", P95_RATIO, 0),
    ]:
        now, old = recent[metric], baseline[metric]
        if None in (now, old):
            alerts.append("Insufficient data")
        elif now > old and now >= max(old * ratio, old + delta):
            alerts.append(label)
    trend = []
    for i in range(RECENT_DAYS):
        d = start + timedelta(days=i)
        trend.append(dict(date=d.isoformat(), p95_ms=daily.get(d, {}).get("p95_ms")))
    return dict(service=service, recent=recent, baseline=baseline, trend=trend,
                alerts=list(dict.fromkeys(alerts)), **totals(rows))
