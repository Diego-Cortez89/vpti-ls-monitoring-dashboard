from conftest import ls_in_stage

def test_revision_approve_flow(client, H):
    i = ls_in_stage(client, H, "Verifikasi Dokumen", 0)
    before = client.get(f"/api/ls/{i}", headers=H["admin"]).json()
    new_w = str(before["weight_kg"] + 111)
    r = client.post(f"/api/ls/{i}/revisions", json={"field": "weight_kg", "new_value": new_w, "reason": "Koreksi timbangan"}, headers=H["verifikator"])
    assert r.status_code == 201
    rid = r.json()["id"]
    d = client.get(f"/api/ls/{i}", headers=H["admin"]).json()
    assert d["stage"] == "Revisi" and d["prev_stage"] == "Verifikasi Dokumen"
    # tidak bisa mengajukan revisi kedua saat masih pending
    assert client.post(f"/api/ls/{i}/revisions", json={"field": "destination", "new_value": "Jepang", "reason": "Salah tujuan"}, headers=H["verifikator"]).status_code == 409
    assert client.post(f"/api/revisions/{rid}/decide", json={"decision": "approve"}, headers=H["viewer"]).status_code == 403
    ok = client.post(f"/api/revisions/{rid}/decide", json={"decision": "approve"}, headers=H["supervisor"])
    assert ok.status_code == 200 and ok.json()["stage"] == "Verifikasi Dokumen"
    after = client.get(f"/api/ls/{i}", headers=H["admin"]).json()
    assert after["weight_kg"] == int(new_w) and after["version"] == before["version"] + 1
    assert after["versions"][-1]["snapshot"]["weight_kg"] == int(new_w)

def test_revision_four_eyes_and_reject(client, H):
    i = ls_in_stage(client, H, "Verifikasi Fisik", 0)
    r = client.post(f"/api/ls/{i}/revisions", json={"field": "destination", "new_value": "Brunei", "reason": "Salah tujuan"}, headers=H["supervisor"])
    rid = r.json()["id"]
    assert client.post(f"/api/revisions/{rid}/decide", json={"decision": "approve"}, headers=H["supervisor"]).status_code == 403
    assert client.post(f"/api/revisions/{rid}/decide", json={"decision": "reject"}, headers=H["admin"]).status_code == 422
    ok = client.post(f"/api/revisions/{rid}/decide", json={"decision": "reject", "note": "Tidak sesuai PI"}, headers=H["admin"])
    assert ok.status_code == 200
    d = client.get(f"/api/ls/{i}", headers=H["admin"]).json()
    assert d["stage"] == "Verifikasi Fisik" and d["destination"] != "Brunei"

def test_invalid_revision_values(client, H):
    i = ls_in_stage(client, H, "Laporan Lapangan", 0)
    assert client.post(f"/api/ls/{i}/revisions", json={"field": "weight_kg", "new_value": "abc", "reason": "Koreksi berat"}, headers=H["verifikator"]).status_code == 422
    assert client.post(f"/api/ls/{i}/revisions", json={"field": "name", "new_value": "x", "reason": "Koreksi berat"}, headers=H["verifikator"]).status_code == 422
