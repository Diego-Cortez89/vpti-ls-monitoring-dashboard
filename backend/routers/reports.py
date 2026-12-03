import io
from datetime import date, datetime, time
from typing import Optional
from collections import Counter
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload
from database import get_db
from models import LS, STAGES, User
from security import current_user
from services import audit
from views import ls_row

router = APIRouter(prefix="/api/reports")
HEAD = ["No. LS", "No. PI", "Customer", "Komoditas", "Berat (kg)", "Tujuan", "Tahap", "Petugas", "Masuk", "Target", "Terbit", "SLA"]

def rows_for(db, stage, date_from, date_to):
    q = db.query(LS).options(joinedload(LS.pi))
    if stage:
        q = q.filter(LS.stage == stage)
    if date_from:
        q = q.filter(LS.submitted_at >= datetime.combine(date_from, time.min))
    if date_to:
        q = q.filter(LS.submitted_at <= datetime.combine(date_to, time.max))
    return [ls_row(l) for l in q.order_by(LS.submitted_at.desc()).all()]

def fmt(s):
    return datetime.fromisoformat(s).strftime("%d-%m-%Y %H:%M") if s else "-"

def table(rows):
    out = []
    for r in rows:
        sla = {"ok": "Aman", "warning": "Hampir", "breach": "Lewat"}.get(r["sla"]["status"], "-") if r["sla"] else "-"
        out.append([r["ls_number"], r["pi_number"], r["customer"], r["commodity"], r["weight_kg"], r["destination"],
                    r["stage"], r["officer"], fmt(r["submitted_at"]), fmt(r["due_at"]), fmt(r["issued_at"]), sla])
    return out

def attach(content, name, mime):
    return Response(content, media_type=mime, headers={"Content-Disposition": f'attachment; filename="{name}"'})

@router.get("/ls.xlsx")
def export_xlsx(stage: str = "", date_from: Optional[date] = None, date_to: Optional[date] = None,
                db: Session = Depends(get_db), user: User = Depends(current_user)):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    rows = rows_for(db, stage, date_from, date_to)
    wb = Workbook()
    ws = wb.active
    ws.title = "Daftar LS"
    ws.append(HEAD)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1E40AF")
        c.alignment = Alignment(horizontal="center")
    for r in table(rows):
        ws.append(r)
    for i, w in enumerate([16, 16, 24, 20, 12, 16, 20, 18, 18, 18, 18, 10], start=1):
        ws.column_dimensions[chr(64 + i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    s2 = wb.create_sheet("Ringkasan")
    s2.append(["Tahap", "Jumlah"])
    cnt = Counter(r["stage"] for r in rows)
    for s in STAGES:
        s2.append([s, cnt.get(s, 0)])
    s2.append(["Total", len(rows)])
    s2.column_dimensions["A"].width = 24
    buf = io.BytesIO()
    wb.save(buf)
    audit(db, user.username, "EXPORT", "Report", None, f"xlsx rows={len(rows)}")
    db.commit()
    return attach(buf.getvalue(), "laporan-ls.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@router.get("/ls.pdf")
def export_pdf(stage: str = "", date_from: Optional[date] = None, date_to: Optional[date] = None,
               db: Session = Depends(get_db), user: User = Depends(current_user)):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    rows = rows_for(db, stage, date_from, date_to)
    st = getSampleStyleSheet()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=20, rightMargin=20, topMargin=24, bottomMargin=24)
    sub = f"Dicetak {datetime.now():%d-%m-%Y %H:%M} oleh {user.full_name} | Tahap: {stage or 'Semua'} | Jumlah: {len(rows)}"
    data = [HEAD] + [[str(c) for c in r] for r in table(rows)[:1000]]
    t = Table(data, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e40af")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 6.5), ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
    ]))
    doc.build([Paragraph("Laporan Monitoring LS - VPTI", st["Title"]), Paragraph(sub, st["Normal"]), Spacer(1, 8), t])
    audit(db, user.username, "EXPORT", "Report", None, f"pdf rows={len(rows)}")
    db.commit()
    return attach(buf.getvalue(), "laporan-ls.pdf", "application/pdf")
