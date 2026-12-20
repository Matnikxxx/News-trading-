from fastapi.testclient import TestClient

from dashboard.backend.app import app

c = TestClient(app)


def test_api_endpoints():
    assert c.get("/api/health").json()["events"] == ["NFP", "CPI", "PPI"]
    assert c.get("/api/history", params={"event": "FOMC"}).status_code == 400   # scope guard
    r = c.get("/api/simulate", params={"win_rate": 0.5, "multiple": 2, "definition": "total_payout", "events": 10}).json()
    assert r["hypothetical"] and r["breakeven_win_rate"] == 0.5
    assert c.get("/api/simulate", params={"win_rate": 0.5, "definition": "bogus"}).status_code == 400
    assert c.get("/").status_code == 200 and b"first-minute" in c.get("/").content
    for ep in ("/api/summary", "/api/upcoming", "/api/live", "/api/research"):
        assert c.get(ep).status_code == 200
