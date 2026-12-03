from conftest import ls_in_stage

def act(client, H, role, ls_id, name, **body):
    return client.post(f"/api/ls/{ls_id}/actions/{name}", json=body, headers=H[role])

def test_full_flow_to_issue(client, H):
    i = ls_in_stage(client, H, "Pengajuan", 0)
    assert act(client, H, "verifikator", i, "start_doc_verification").status_code == 200
    # tidak bisa selesai sebelum semua dokumen valid
    d = client.get(f"/api/ls/{i}", headers=H["admin"]).json()
    for doc in d["documents"]:
        r = client.post(f"/api/ls/{i}/documents/{doc['id']}/verify", json={"status": "Ditolak"}, headers=H["verifikator"])
        assert r.status_code == 422  # alasan wajib
    assert act(client, H, "verifikator", i, "complete_doc_verification").status_code == 409
    for doc in d["documents"]:
        client.post(f"/api/ls/{i}/documents/{doc['id']}/verify", json={"status": "Valid"}, headers=H["verifikator"])
    assert act(client, H, "verifikator", i, "complete_doc_verification").status_code == 200
    assert act(client, H, "verifikator", i, "complete_physical", result="Sesuai").status_code == 422  # catatan wajib
    assert act(client, H, "verifikator", i, "complete_physical", result="Sesuai", note="OK").status_code == 200
    assert act(client, H, "verifikator", i, "submit_field_report", note="Laporan lengkap").status_code == 200
    assert act(client, H, "verifikator", i, "final_verify").status_code == 200
    # four-eyes: verifikator bukan approver; supervisor berbeda user -> boleh
    assert act(client, H, "verifikator", i, "approve_issue").status_code == 403
    r = act(client, H, "supervisor", i, "approve_issue")
    assert r.status_code == 200 and r.json()["stage"] == "Terbit"
    d = client.get(f"/api/ls/{i}", headers=H["admin"]).json()
    assert d["issued_at"] and d["sla"] is None
    assert [h["to_stage"] for h in d["history"]][-1] == "Terbit"

def test_wrong_stage_and_viewer_blocked(client, H):
    i = ls_in_stage(client, H, "Pengajuan", 1)
    assert act(client, H, "verifikator", i, "final_verify").status_code == 409
    assert act(client, H, "viewer", i, "start_doc_verification").status_code == 403

def test_four_eyes_same_user_cannot_approve(client, H):
    i = ls_in_stage(client, H, "Verifikasi Final", 0)
    assert act(client, H, "supervisor", i, "final_verify").status_code == 200
    assert act(client, H, "supervisor", i, "approve_issue").status_code == 403
    assert act(client, H, "admin", i, "reject_issue").status_code == 422  # alasan wajib
    assert act(client, H, "admin", i, "reject_issue", note="Perlu cek ulang").status_code == 200

def test_attachment_validation(client, H):
    i = ls_in_stage(client, H, "Verifikasi Fisik", 0)
    bad = client.post(f"/api/ls/{i}/attachments", files={"file": ("x.exe", b"MZ", "application/octet-stream")}, headers=H["verifikator"])
    assert bad.status_code == 400
    fake = client.post(f"/api/ls/{i}/attachments", files={"file": ("x.pdf", b"bukan pdf", "application/pdf")}, headers=H["verifikator"])
    assert fake.status_code == 400
    ok = client.post(f"/api/ls/{i}/attachments", files={"file": ("bukti.pdf", b"%PDF-1.4 test", "application/pdf")}, headers=H["verifikator"])
    assert ok.status_code == 201
    dl = client.get(f"/api/attachments/{ok.json()['id']}", headers=H["viewer"])
    assert dl.status_code == 200 and dl.content.startswith(b"%PDF")
