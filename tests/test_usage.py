from app import app
from cleaning import clean
from metrics import totals

sample = dict(service="search", date="2026-10-02", requests=100, errors=3,
              cost_usd=5, p95_ms=27)
client = app.test_client()


def test_duplicate_types():
    rows, issues = clean([sample, sample.copy(), dict(sample, errors=4)])
    assert rows == [sample]
    assert [i["type"] for i in issues if "duplicate" in i["type"]] == [
        "duplicate", "conflicting_duplicate"]


def test_missing_and_order():
    bad = dict(sample, cost_usd=-1, p95_ms=None)
    rows, issues = clean([bad, dict(sample, date="2026-10-01", requests=900)])
    assert rows[1] == dict(bad, cost_usd=None)
    assert bad["cost_usd"] == -1
    assert totals(rows) == dict(cost_usd=5, cost_incomplete=True, requests=1000,
                                errors=6, error_pct=0.6)
    assert {"negative_cost", "missing_p95"} <= {i["type"] for i in issues}


def test_exact_names():
    rows, issues = clean([dict(sample, service="Search"), sample])
    assert rows == [sample]
    assert issues[0]["type"] == "unknown_service"


def test_audit():
    issues = client.get("/api/issues").json["issues"]
    assert any(i["type"] == "unknown_service" and "web-gateway" in i["note"] for i in issues)
    assert dict(type="missing_service", date="2026-10-19", service="web-gateway") in issues


def test_dashboard():
    assert client.get("/").status_code == 200
    assert client.get("/api/usage?service=Search").status_code == 400
    data = client.get("/api/usage").json
    assert len(data["rows"]) == 239
    assert data["kpi_service"] == "search"
    assert len(data["services"]) == 8
    assert data["cost_incomplete"]
    assert all(len(s["trend"]) == 7 for s in data["services"])


def test_search():
    d = client.get("/api/usage?service=search").json
    assert len(d["rows"]) == 30
    assert d["rows"][8]["cost_usd"] is None
    assert d["cost_incomplete"]
    assert d["services"][0]["alerts"] == ["Error spike", "Latency spike"]
