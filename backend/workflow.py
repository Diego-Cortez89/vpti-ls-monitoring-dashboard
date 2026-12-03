from datetime import datetime
from fastapi import HTTPException
from models import Inspection
from services import audit, notify, set_stage

STAFF = ("verifikator", "supervisor", "admin")
APPROVER = ("supervisor", "admin")

ACTIONS = {
    "start_doc_verification": dict(frm="Pengajuan", to="Verifikasi Dokumen", roles=STAFF),
    "complete_doc_verification": dict(frm="Verifikasi Dokumen", to="Verifikasi Fisik", roles=STAFF),
    "complete_physical": dict(frm="Verifikasi Fisik", to="Laporan Lapangan", roles=STAFF),
    "submit_field_report": dict(frm="Laporan Lapangan", to="Verifikasi Final", roles=STAFF),
    "final_verify": dict(frm="Verifikasi Final", to="Menunggu Approval", roles=STAFF),
    "approve_issue": dict(frm="Menunggu Approval", to="Terbit", roles=APPROVER),
    "reject_issue": dict(frm="Menunggu Approval", to="Verifikasi Final", roles=APPROVER),
}

def final_verifier(ls):
    for h in reversed(ls.history):
        if h.to_stage == "Menunggu Approval":
            return h.by_user
    return None

def available_actions(ls, user):
    out = []
    for name, a in ACTIONS.items():
        if ls.stage != a["frm"] or user.role not in a["roles"]:
            continue
        if name == "approve_issue" and final_verifier(ls) == user.username:
            continue  # four-eyes
        out.append(name)
    return out

def _latest(ls, kind):
    items = [i for i in ls.inspections if i.kind == kind]
    return items[-1] if items else None

def run_action(db, ls, name, user, note, result):
    a = ACTIONS.get(name)
    if not a:
        raise HTTPException(404, "Aksi tidak dikenal")
    if user.role not in a["roles"]:
        raise HTTPException(403, "Role Anda tidak berwenang untuk aksi ini")
    if ls.stage != a["frm"]:
        raise HTTPException(409, f"Aksi tidak valid pada tahap '{ls.stage}'")
    note = (note or "").strip() or None
    now = datetime.now()
    tag = f"WF_{name.upper()}"

    if name == "complete_doc_verification":
        bad = [d.name for d in ls.documents if d.status != "Valid"]
        if bad:
            raise HTTPException(409, "Dokumen belum valid: " + ", ".join(bad))
    elif name == "complete_physical":
        if result not in ("Sesuai", "Tidak Sesuai"):
            raise HTTPException(422, "Hasil pemeriksaan wajib: Sesuai atau Tidak Sesuai")
        if not note:
            raise HTTPException(422, "Catatan pemeriksaan wajib diisi")
        db.add(Inspection(ls_id=ls.id, kind="Fisik", inspector=user.full_name, inspected_at=now, result=result, notes=note))
        if result == "Tidak Sesuai":
            notify(db, f"{ls.ls_number}: pemeriksaan fisik Tidak Sesuai. Perlu revisi data.", ls.id, role="supervisor", level="warning")
            audit(db, user.username, tag, "LS", ls.id, "Tidak Sesuai: " + note)
            db.commit()
            return "Hasil 'Tidak Sesuai' dicatat. LS tetap di tahap ini; ajukan revisi data bila perlu."
    elif name == "submit_field_report":
        if not note:
            raise HTTPException(422, "Isi laporan lapangan wajib diisi")
        db.add(Inspection(ls_id=ls.id, kind="Laporan Lapangan", inspector=user.full_name, inspected_at=now, result="Lengkap", notes=note))
    elif name == "final_verify":
        fisik = _latest(ls, "Fisik")
        if not fisik or fisik.result != "Sesuai":
            raise HTTPException(409, "Pemeriksaan fisik belum 'Sesuai'")
        if not _latest(ls, "Laporan Lapangan"):
            raise HTTPException(409, "Laporan lapangan belum ada")
        if any(d.status != "Valid" for d in ls.documents):
            raise HTTPException(409, "Masih ada dokumen yang belum valid")
    elif name == "approve_issue":
        if final_verifier(ls) == user.username:
            raise HTTPException(403, "Prinsip four-eyes: pemverifikasi akhir tidak boleh menyetujui LS yang sama")
        ls.issued_at = now
    elif name == "reject_issue":
        if not note:
            raise HTTPException(422, "Alasan penolakan wajib diisi")

    fv = final_verifier(ls)
    set_stage(db, ls, a["to"], user.username, note)
    if name == "final_verify":
        notify(db, f"{ls.ls_number} menunggu approval penerbitan", ls.id, role="supervisor")
    elif name == "approve_issue" and fv:
        notify(db, f"{ls.ls_number} telah terbit", ls.id, user=fv, level="info")
    elif name == "reject_issue" and fv:
        notify(db, f"{ls.ls_number} dikembalikan: {note}", ls.id, user=fv, level="warning")
    audit(db, user.username, tag, "LS", ls.id, f"{a['frm']} -> {a['to']}" + (f" | {note}" if note else ""))
    db.commit()
    return f"Berhasil. Tahap sekarang: {a['to']}"
