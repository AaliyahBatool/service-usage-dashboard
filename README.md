# Service health

Start with search. It triggered both alerts for October 24-30, 2026. Select it in the dashboard to compare its error rate and latency with the previous two weeks.

### Live Demo : https://service-usage-dashboard-3osf.onrender.com/ (may take about 30 seconds to wake up)

## Run it

**Windows PowerShell** (Python 3.12), from the project folder:

```
.\run.cmd
```

The script installs dependencies and starts Flask.

**macOS, Linux or any other terminal:**

```
python -m pip install -r requirements.txt && python app.py
```

Open the [dashboard](http://127.0.0.1:5000/). After setup, you can restart it with `python app.py`. Restart after replacing `service-usage.json` because the app cleans the file at startup.

Inspect [all usage](http://127.0.0.1:5000/api/usage), [search only](http://127.0.0.1:5000/api/usage?service=search), or the [full cleaning log](http://127.0.0.1:5000/api/issues). The log uses one-based row numbers and always covers all services.

**Render** — Create a Python web service with build command `pip install -r requirements.txt` and start command `gunicorn app:app`.

## Tests

```
python -m pytest -q
```

The six tests cover cleaning, duplicate conflicts, weighted error rates, service filtering, the audit log and search alerts. Some assertions use the supplied October dataset.

## Data issues found

Of 241 input rows, 239 remain in the dashboard.

- **Duplicate** - Kept payments-api row 90 and dropped its identical copy, row 91, for October 12.
- **Negative cost** - Cleared search's October 9 cost of -$130.28 and kept its requests, errors and latency.
- **Missing p95** - Left media-resize on October 5 and auth-api on October 15 as gaps and excluded them from latency calculations.
- **Unknown name** - Quarantined `Payments-API` on October 19 because it failed the exact match against the eight allowed names.
- **Missing service-day** - Logged web-gateway as missing on October 19. The quarantined row's 588,035 requests and 46 ms p95 fit its usual pattern, but I left the attribution unconfirmed.
- **Out-of-order row** - ledger for October 25 appeared among the October 26 rows. Sorting by date at load fixes it, so it is not logged as an issue.

## Decisions

- **Duplicates** - The first row for each date and service wins. Differences in any original field produce a separate `conflicting_duplicate` issue.
- **Cost** - Sum known amounts. Mark search, web-gateway and the overall total incomplete because a cost or a whole day is missing.
- **Error rate** - Divide total errors by total requests so quiet days carry less weight.
- **Latency** - Plot daily p95 separately for each service. The KPI shows the selected service's seven-day mean daily p95. All services shows the highest of those means.
- **Alerts** - Compare each service's latest seven calendar days with its preceding 14 days (`BASELINE_DAYS` in `metrics.py`). Anchor both windows to the last date in the file. Require at least four recent and seven baseline days with usable data for each metric.

| Badge | Trigger |
| --- | --- |
| Error spike | Error rate rises by at least 50% and 0.1 percentage points |
| Latency spike | Mean daily p95 rises by at least 30% |

For a zero baseline, any positive latency increase qualifies. Error rate still has to rise by at least 0.1 percentage points.

- **Not built** - Date range filter and text search.

## Limitations

- Search began degrading on October 21, inside the October 10-23 baseline. Those last three days raise the comparison level and make the October 24-30 increase look smaller.
- Daily p95 values cannot tell us the true percentile across a week of requests. The seven-day mean summarizes typical daily performance.

## What I'd change

I'd first compare search against a period that ends before October 21 and show both results side by side. That would tell the ops lead how much the early slowdown affected the alert.

I'd also ask the data producer for a stable service ID. That would let us verify the October 19 row and recover missing usage without guessing from traffic patterns.
