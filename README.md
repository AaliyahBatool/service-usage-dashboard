# Service health

With Python 3.12 installed, run from this directory in PowerShell or a terminal.

    python -m pip install -r requirements.txt && python app.py

For Windows PowerShell 5 use run.cmd instead (from PowerShell use .\run.cmd).
After setup, python app.py starts the dashboard at http://127.0.0.1:5000.
Run tests with python -m pytest -q. The SVG chart needs no CDN.

GET /api/usage returns full-period rows, totals and service profiles.
Use /api/usage?service=search for one exact service. Empty means all.
GET /api/issues lists findings with one-based source positions where applicable.
The audit covers the entire dataset regardless of the dashboard filter.

The startup loader quarantines non-exact names without guessing replacements.
First source row wins per date and service. Conflicts compare original fields.
Missing days are checked across the observed calendar. Negative costs become null.
Cost sums include known amounts only. A missing amount or absent service-day
flags the service and overall cost as incomplete. Errors and requests still count.
Rates are total errors divided by total requests, expressed as percentages.

The chart plots daily p95 per service with gaps for missing values. The KPI
uses the selected service's mean reported daily p95 or the highest such mean.
This is not a percentile calculated from pooled requests.

metrics.py defines BASELINE_DAYS = 14. Compare the latest seven calendar days
ending on the dataset maximum with the preceding 14. Require at least half
each window rounded up per metric (positive request days or present p95).
Flag a rate increase of at least 50% and 0.1 percentage points, or a latency
increase of at least 30%. From zero, require a positive increase and apply
the same absolute floor.

Search's degradation begins October 21 inside the October 10–23 baseline.
The elevated baseline understates the increase for October 24–30 compared
with a fully healthy period.
