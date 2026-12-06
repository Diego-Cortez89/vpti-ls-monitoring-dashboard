"""Ekspor laporan LS ke Excel (.xlsx) dan PDF.

GET /api/export/ls.xlsx dan GET /api/export/ls.pdf
Query opsional: stage, date_from, date_to (YYYY-MM-DD, berdasarkan tanggal pengajuan).
Bisa diakses semua pengguna yang login; setiap ekspor tercatat di audit log.
"""
import logging
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from config import SLA_HOURS
from database import get_db
from models import LS, PI, STAGES, User
from report_builders import build_pdf, build_xlsx
from security import current_user
from services import audit
from sla import issued_on_time, sla_info

router = APIRouter(prefix="/api/export")

BUCKET_LABEL = {"ok": "Aman", "warning": "Hampir", "breach": "Lewat"}
MEDIA = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pdf": "application/pdf",
}


def _parse_date(value: str, label: str) -> Optional[date]:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise HTTPException(422, f"Tanggal {label} tidak valid, gunakan format YYYY-MM-DD")


def _classify(l, now):
    """(kelompok, label, persen) status SLA. LS terbit dinilai dari riwayat tahapnya."""
    if l.stage == "Terbit":
        if issued_on_time(l):
            return "ok", "Terbit sesuai SLA", None
        return "breach", "Terbit melebihi SLA", None
    info = sla_info(l, now)
    if not info:
        return "none", "-", None
    return info["status"], BUCKET_LABEL[info["status"]], info["pct"]


def _collect(db: Session, user: User, stage: str, date_from: str, date_to: str) -> dict:
    if stage and stage not in STAGES:
        raise HTTPException(422, "Tahap tidak dikenal")
    df, dt = _parse_date(date_from, "awal"), _parse_date(date_to, "akhir")
    if df and dt and df > dt:
        raise HTTPException(422, "Tanggal awal tidak boleh setelah tanggal akhir")

    q = db.query(LS).join(PI).options(joinedload(LS.pi), joinedload(LS.history))
    if stage:
        q = q.filter(LS.stage == stage)
    if df:
        q = q.filter(LS.submitted_at >= datetime.combine(df, time.min))
    if dt:
        q = q.filter(LS.submitted_at < datetime.combine(dt + timedelta(days=1), time.min))
    items = q.order_by(LS.submitted_at.desc()).all()

    now = datetime.now()
    rows, cls = [], []
    for l in items:
        bucket, label, pct = _classify(l, now)
        cls.append(bucket)
        rows.append({
            "no_ls": l.ls_number, "no_pi": l.pi.pi_number, "customer": l.pi.customer, "commodity": l.pi.commodity,
            "destination": l.destination, "weight": l.weight_kg, "officer": l.officer or "-", "stage": l.stage,
            "sla_label": label, "sla_bucket": bucket, "sla_pct": pct,
            "submitted": l.submitted_at, "due": l.due_at, "issued": l.issued_at, "version": l.version,
        })

    issued = [l for l in items if l.stage == "Terbit"]
    done = [l for l in issued if l.issued_at and l.submitted_at]
    avg = round(sum((l.issued_at - l.submitted_at).total_seconds() for l in done) / 3600 / len(done), 1) if done else 0.0
    comp = round(100 * sum(1 for l in issued if issued_on_time(l)) / len(issued)) if issued else None
    active_sla = Counter(b for l, b in zip(items, cls) if l.stage != "Terbit")

    stages = []
    for st in STAGES:
        sel = [b for l, b in zip(items, cls) if l.stage == st]
        stages.append({"stage": st, "limit_h": SLA_HOURS.get(st), "total": len(sel),
                       "ok": sel.count("ok"), "warning": sel.count("warning"), "breach": sel.count("breach")})

    off = defaultdict(lambda: {"total": 0, "issued": 0, "active": 0, "breach": 0})
    for l, b in zip(items, cls):
        o = off[l.officer or "-"]
        o["total"] += 1
        o["issued" if l.stage == "Terbit" else "active"] += 1
        o["breach"] += 1 if b == "breach" else 0
    officers = [{"officer": k, **v} for k, v in sorted(off.items(), key=lambda kv: -kv[1]["total"])]

    period = "semua tanggal" if not (df or dt) else f"{df:%d/%m/%Y}" if df and not dt else \
        f"sampai {dt:%d/%m/%Y}" if dt and not df else f"{df:%d/%m/%Y} s.d. {dt:%d/%m/%Y}"
    filters = f"Tahap: {stage or 'Semua'}  |  Periode pengajuan: {period}  |  {len(rows)} LS"
    return {
        "title": "Laporan LS Monitoring & Control Center", "generated": now,
        "by": f"{user.full_name} ({user.role})", "filters": filters,
        "summary": {"total": len(items), "active": len(items) - len(issued), "issued": len(issued),
                    "avg_cycle_hours": avg, "compliance": comp, "sla_ok": active_sla.get("ok", 0),
                    "sla_warning": active_sla.get("warning", 0), "sla_breach": active_sla.get("breach", 0)},
        "stages": stages, "officers": officers, "rows": rows,
    }


def _export(fmt: str, db: Session, user: User, stage: str, date_from: str, date_to: str) -> Response:
    data = _collect(db, user, stage, date_from, date_to)
    try:
        content = build_xlsx(data) if fmt == "xlsx" else build_pdf(data)
    except ImportError as e:
        raise HTTPException(500, f"Pustaka laporan belum terpasang ({e.name}). Jalankan: pip install openpyxl reportlab")
    try:
        audit(db, user.username, "EXPORT", "Laporan", None, f"{fmt.upper()} | {data['filters']}")
        db.commit()
    except Exception:  # pencatatan audit tidak boleh menggagalkan unduhan, tetapi harus terlihat di log
        db.rollback()
        logging.getLogger("vpti").exception("Gagal mencatat audit ekspor laporan")
    name = f"laporan-ls-{datetime.now():%Y%m%d-%H%M}.{fmt}"
    return Response(content, media_type=MEDIA[fmt], headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/ls.xlsx")
def export_xlsx(stage: str = "", date_from: str = "", date_to: str = "",
                db: Session = Depends(get_db), user: User = Depends(current_user)):
    return _export("xlsx", db, user, stage, date_from, date_to)


@router.get("/ls.pdf")
def export_pdf(stage: str = "", date_from: str = "", date_to: str = "",
               db: Session = Depends(get_db), user: User = Depends(current_user)):
    return _export("pdf", db, user, stage, date_from, date_to)
