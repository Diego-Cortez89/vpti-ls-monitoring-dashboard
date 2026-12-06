import json, os, uuid
from datetime import datetime, time
from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload
from config import UPLOAD_DIR, MAX_UPLOAD_MB
from database import get_db
from models import LS, PI, Revision, Attachment, User
from security import current_user, require_roles
from services import audit, notify, set_stage, add_version
from sla import sla_info, issued_on_time
from views import ls_row, iso
from workflow import STAFF, APPROVER, run_action, available_actions

router = APIRouter(prefix="/api")
FIELDS = ("weight_kg", "destination", "commodity")

class ActionIn(BaseModel):
    note: Optional[str] = None
    result: Optional[str] = None

class DocVerifyIn(BaseModel):
    status: Literal["Valid", "Ditolak"]
    note: Optional[str] = None

class RevisionIn(BaseModel):
    field: Literal["weight_kg", "destination", "commodity"]
    new_value: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=5, max_length=500)

class DecisionIn(BaseModel):
    decision: Literal["approve", "reject"]
    note: Optional[str] = None

def get_ls(db, ls_id):
    l = db.get(LS, ls_id)
    if not l:
        raise HTTPException(404, "LS tidak ditemukan")
    return l

def get_field(l, f):
    return {"weight_kg": str(l.weight_kg), "destination": l.destination, "commodity": l.pi.commodity}[f]

def set_field(l, f, v):
    if f == "weight_kg":
        l.weight_kg = int(v)
    elif f == "destination":
        l.destination = v
    else:
        l.pi.commodity = v

def rev_dict(r, l=None):
    d = {"id": r.id, "ls_id": r.ls_id, "field": r.field, "old": r.old_value, "new": r.new_value,
         "reason": r.reason, "status": r.status, "requested_by": r.requested_by,
         "requested_at": iso(r.requested_at), "decided_by": r.decided_by, "decided_at": iso(r.decided_at),
         "decision_note": r.decision_note}
    if l:
        d.update(ls_number=l.ls_number, customer=l.pi.customer)
    return d

def build_detail(l, user):
    pending = any(r.status == "Diajukan" for r in l.revisions)
    return {**ls_row(l), "prev_stage": l.prev_stage,
            "documents": [{"id": d.id, "name": d.name, "status": d.status, "note": d.note, "verified_by": d.verified_by} for d in l.documents],
            "inspections": [{"kind": i.kind, "inspector": i.inspector, "inspected_at": iso(i.inspected_at), "result": i.result, "notes": i.notes} for i in l.inspections],
            "revisions": [rev_dict(r) for r in l.revisions],
            "history": [{"from_stage": h.from_stage, "to_stage": h.to_stage, "by_user": h.by_user, "note": h.note, "at": iso(h.at)} for h in l.history],
            "versions": [{"version": v.version, "snapshot": json.loads(v.snapshot), "changed_by": v.changed_by, "reason": v.reason, "at": iso(v.at)} for v in l.versions],
            "attachments": [{"id": a.id, "kind": a.kind, "filename": a.filename, "size": a.size, "uploaded_by": a.uploaded_by, "uploaded_at": iso(a.uploaded_at)} for a in l.attachments],
            "available_actions": available_actions(l, user),
            "can_verify_docs": l.stage == "Verifikasi Dokumen" and user.role in STAFF,
            "can_revise": user.role in STAFF and l.stage not in ("Terbit", "Revisi") and not pending,
            "can_upload": user.role in STAFF and l.stage != "Terbit"}

def sla_bucket(l):
    """Kelompok SLA untuk filter: LS aktif memakai status tahap berjalan;
    LS terbit: sesuai SLA semua tahap -> ok, ada tahap melewati batas -> breach (sama dengan donat dashboard)."""
    info = sla_info(l)
    if info:
        return info["status"]
    if l.stage == "Terbit" and l.issued_at:
        return "ok" if issued_on_time(l) else "breach"
    return None

@router.get("/ls")
def list_ls(search: str = "", stage: str = "", today: bool = False, sla: str = "", officer: str = "",
            db: Session = Depends(get_db), _=Depends(current_user)):
    q = db.query(LS).join(PI).options(joinedload(LS.pi))
    if search:
        like = f"%{search}%"
        q = q.filter(or_(LS.ls_number.ilike(like), PI.pi_number.ilike(like), PI.customer.ilike(like)))
    if stage:
        q = q.filter(LS.stage == stage)
    if officer:
        q = q.filter(LS.officer == officer)
    if today:
        q = q.filter(LS.submitted_at >= datetime.combine(datetime.now().date(), time.min))
    items = q.order_by(LS.submitted_at.desc()).all()
    if sla:
        items = [l for l in items if sla_bucket(l) == sla]
    return [ls_row(l) for l in items]

@router.get("/ls/{ls_id}")
def ls_detail(ls_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    l = get_ls(db, ls_id)
    audit(db, user.username, "VIEW", "LS", l.id)
    db.commit()
    return build_detail(l, user)

@router.post("/ls/{ls_id}/actions/{action}")
def do_action(ls_id: int, action: str, body: ActionIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    l = get_ls(db, ls_id)
    msg = run_action(db, l, action, user, body.note, body.result)
    return {"message": msg, "stage": l.stage}

@router.post("/ls/{ls_id}/documents/{doc_id}/verify")
def verify_doc(ls_id: int, doc_id: int, body: DocVerifyIn, db: Session = Depends(get_db),
               user: User = Depends(require_roles(*STAFF))):
    l = get_ls(db, ls_id)
    if l.stage != "Verifikasi Dokumen":
        raise HTTPException(409, "Dokumen hanya dapat diverifikasi pada tahap Verifikasi Dokumen")
    d = next((x for x in l.documents if x.id == doc_id), None)
    if not d:
        raise HTTPException(404, "Dokumen tidak ditemukan")
    note = (body.note or "").strip() or None
    if body.status == "Ditolak" and not note:
        raise HTTPException(422, "Alasan penolakan dokumen wajib diisi")
    d.status, d.note, d.verified_by, d.verified_at = body.status, note, user.username, datetime.now()
    audit(db, user.username, "DOC_VERIFY", "Document", d.id, f"{l.ls_number}/{d.name}: {body.status}")
    db.commit()
    return {"message": f"Dokumen {d.name}: {body.status}"}

# ---------- Revisi & approval (Phase 4) ----------
@router.post("/ls/{ls_id}/revisions", status_code=201)
def request_revision(ls_id: int, body: RevisionIn, db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    l = get_ls(db, ls_id)
    if l.stage in ("Terbit", "Revisi"):
        raise HTTPException(409, f"LS pada tahap '{l.stage}' tidak dapat direvisi")
    new = body.new_value.strip()
    if body.field == "weight_kg" and (not new.isdigit() or int(new) <= 0):
        raise HTTPException(422, "Berat harus berupa angka positif")
    old = get_field(l, body.field)
    if new == old:
        raise HTTPException(422, "Nilai baru sama dengan nilai saat ini")
    l.prev_stage = l.stage
    r = Revision(ls_id=l.id, field=body.field, old_value=old, new_value=new, reason=body.reason.strip(),
                 status="Diajukan", requested_by=user.username)
    db.add(r)
    set_stage(db, l, "Revisi", user.username, f"Revisi {body.field}: {old} -> {new}")
    notify(db, f"Revisi diajukan untuk {l.ls_number} ({body.field}: {old} -> {new})", l.id, role="supervisor", level="warning")
    audit(db, user.username, "REV_REQUEST", "LS", l.id, f"{body.field}: {old} -> {new} | {body.reason}")
    db.commit()
    return {"message": "Revisi diajukan, menunggu persetujuan supervisor", "id": r.id}

@router.get("/revisions")
def list_revisions(status: str = "", db: Session = Depends(get_db), _=Depends(current_user)):
    q = db.query(Revision)
    if status:
        q = q.filter(Revision.status == status)
    out = []
    for r in q.order_by(Revision.id.desc()).limit(200).all():
        out.append(rev_dict(r, db.get(LS, r.ls_id)))
    return out

@router.post("/revisions/{rid}/decide")
def decide(rid: int, body: DecisionIn, db: Session = Depends(get_db), user: User = Depends(require_roles(*APPROVER))):
    r = db.get(Revision, rid)
    if not r:
        raise HTTPException(404, "Revisi tidak ditemukan")
    if r.status != "Diajukan":
        raise HTTPException(409, "Revisi sudah diputuskan")
    if r.requested_by == user.username:
        raise HTTPException(403, "Prinsip four-eyes: pengaju revisi tidak boleh menyetujui revisinya sendiri")
    note = (body.note or "").strip() or None
    if body.decision == "reject" and not note:
        raise HTTPException(422, "Alasan penolakan wajib diisi")
    l = db.get(LS, r.ls_id)
    if body.decision == "approve":
        set_field(l, r.field, r.new_value)
        l.version += 1
        add_version(db, l, user.username, f"{r.field}: {r.old_value} -> {r.new_value}. {r.reason}")
        r.status = "Disetujui"
    else:
        r.status = "Ditolak"
    r.decided_by, r.decided_at, r.decision_note = user.username, datetime.now(), note
    set_stage(db, l, l.prev_stage or "Verifikasi Dokumen", user.username, f"Revisi {r.status.lower()}")
    l.prev_stage = None
    notify(db, f"Revisi {l.ls_number} {r.status.lower()}" + (f": {note}" if note else ""), l.id,
           user=r.requested_by, level="info" if r.status == "Disetujui" else "warning")
    audit(db, user.username, "REV_" + body.decision.upper(), "Revision", r.id, f"{l.ls_number} {r.field}")
    db.commit()
    return {"message": f"Revisi {r.status.lower()}", "stage": l.stage}

# ---------- Lampiran ----------
ALLOWED = {".pdf": b"%PDF", ".png": b"\x89PNG", ".jpg": b"\xff\xd8", ".jpeg": b"\xff\xd8"}

@router.post("/ls/{ls_id}/attachments", status_code=201)
async def upload(ls_id: int, kind: str = Form("Bukti Pemeriksaan"), file: UploadFile = File(...),
                 db: Session = Depends(get_db), user: User = Depends(require_roles(*STAFF))):
    l = get_ls(db, ls_id)
    if l.stage == "Terbit":
        raise HTTPException(409, "LS sudah terbit")
    name = os.path.basename(file.filename or "file")
    ext = os.path.splitext(name)[1].lower()
    if ext not in ALLOWED:
        raise HTTPException(400, "Tipe file harus PDF, JPG, atau PNG")
    data = await file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"Ukuran file maksimal {MAX_UPLOAD_MB} MB")
    if not data.startswith(ALLOWED[ext]):
        raise HTTPException(400, "Isi file tidak sesuai ekstensi")
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    stored = uuid.uuid4().hex + ext
    with open(os.path.join(UPLOAD_DIR, stored), "wb") as f:
        f.write(data)
    a = Attachment(ls_id=l.id, kind=kind[:50], filename=name[:200], stored_name=stored, size=len(data), uploaded_by=user.username)
    db.add(a)
    db.flush()
    audit(db, user.username, "UPLOAD", "Attachment", a.id, f"{l.ls_number}: {name}")
    db.commit()
    return {"message": "File diunggah", "id": a.id}

@router.get("/attachments/{aid}")
def download_attachment(aid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    a = db.get(Attachment, aid)
    path = os.path.join(UPLOAD_DIR, a.stored_name) if a else ""
    if not a or not os.path.isfile(path):
        raise HTTPException(404, "File tidak ditemukan")
    audit(db, user.username, "DOWNLOAD", "Attachment", a.id)
    db.commit()
    return FileResponse(path, filename=a.filename)
