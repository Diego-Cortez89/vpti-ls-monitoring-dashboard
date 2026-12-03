def test_exports(client, H):
    x = client.get("/api/reports/ls.xlsx", headers=H["viewer"])
    assert x.status_code == 200 and x.content[:2] == b"PK"
    p = client.get("/api/reports/ls.pdf", params={"stage": "Terbit"}, headers=H["viewer"])
    assert p.status_code == 200 and p.content.startswith(b"%PDF")

def test_stats_and_sla(client, H):
    s = client.get("/api/stats", headers=H["viewer"]).json()
    assert s["total"] == 30 and len(s["throughput"]) == 14
    o = client.get("/api/sla/overview", headers=H["viewer"]).json()
    assert len(o["stages"]) == 7
    summ = client.get("/api/dashboard/summary", headers=H["viewer"]).json()
    assert set(summ["sla"]) == {"ok", "warning", "breach"}

def test_notifications_and_scan(client, H):
    n = client.get("/api/notifications", headers=H["supervisor"]).json()
    assert n["unread"] > 0
    client.post("/api/notifications/read-all", headers=H["supervisor"])
    assert client.get("/api/notifications", headers=H["supervisor"]).json()["unread"] == 0
    assert client.post("/api/sla/scan", headers=H["viewer"]).status_code == 403
    assert client.post("/api/sla/scan", headers=H["supervisor"]).json()["created"] == 0  # tanpa duplikat

def test_audit_access(client, H):
    assert client.get("/api/audit", headers=H["supervisor"]).status_code == 200
    assert client.get("/api/audit", headers=H["verifikator"]).status_code == 403
