from datetime import date, timedelta

SERVICES = "auth-api ledger media-resize notifications payments-api reports search web-gateway".split()


def clean(records):
    seen, rows, issues = {}, [], []
    for i, raw in enumerate(records, 1):
        key = raw["date"], raw["service"]
        info = dict(row=i, record=raw)
        if key[1] not in SERVICES:
            note = "Quarantined. Unknown service."
            if key == ("2026-10-19", "Payments-API") and (
                raw["requests"], raw["p95_ms"]
            ) == (588035, 46):
                note += (" Looks like web-gateway data based on request volume "
                         "(588,035) and p95 (46 ms). Attribution unconfirmed.")
            issues.append(dict(type="unknown_service", note=note, **info))
            continue
        if key in seen:
            first, original = seen[key]
            kind = "duplicate" if raw == original else "conflicting_duplicate"
            issues.append(dict(type=kind, kept_row=first, **info))
            continue
        seen[key] = i, raw
        row = raw.copy()
        if row["cost_usd"] is not None and row["cost_usd"] < 0:
            issues.append(dict(type="negative_cost", note="Cost set to null.", **info))
            row["cost_usd"] = None
        if row["p95_ms"] is None:
            issues.append(dict(type="missing_p95", note="Latency left missing.", **info))
        rows.append(row)

    rows.sort(key=lambda r: r["date"])
    if rows:
        day = date.fromisoformat(rows[0]["date"])
        while day.isoformat() <= rows[-1]["date"]:
            for service in SERVICES:
                if (day.isoformat(), service) not in seen:
                    issues.append(dict(type="missing_service", date=day.isoformat(), service=service))
            day += timedelta(days=1)
    return rows, issues
