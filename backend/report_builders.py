"""Pembuat berkas laporan LS: Excel (.xlsx) dan PDF.

Fungsi di sini hanya menerima data biasa (dict) sehingga tidak bergantung pada database
maupun FastAPI. Router `routers/exports.py` yang menyusun data lalu memanggil fungsi ini.

Dependensi: pip install openpyxl reportlab
"""
import io
from xml.sax.saxutils import escape

NAVY = "12304D"
BUCKET_COLOR = {"ok": "047857", "warning": "B45309", "breach": "BE123C"}
BUCKET_FILL = {"ok": "D1FAE5", "warning": "FEF3C7", "breach": "FFE4E6"}


def _dt(x):
    return x.strftime("%d/%m/%Y %H:%M") if x else "-"


# ----------------------------------------------------------------------------- Excel
def build_xlsx(d: dict) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.properties import PageSetupProperties

    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor=NAVY)
    thin = Side(style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)

    def header(ws, row, cols):
        for i, c in enumerate(cols, 1):
            cell = ws.cell(row=row, column=i, value=c)
            cell.font, cell.fill, cell.alignment, cell.border = head_font, head_fill, center, border

    def widths(ws, ws_widths):
        for i, w in enumerate(ws_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

    def landscape(ws):
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)

    wb = Workbook()

    # --- Sheet 1: Ringkasan
    ws = wb.active
    ws.title = "Ringkasan"
    ws["A1"] = d["title"]
    ws["A1"].font = Font(size=16, bold=True, color=NAVY)
    ws["A2"] = f"Dibuat {_dt(d['generated'])} oleh {d['by']}"
    ws["A3"] = d["filters"]
    for c in ("A2", "A3"):
        ws[c].font = Font(color="475569")
    s = d["summary"]
    kpis = [
        ("Total LS", s["total"], "0"),
        ("LS aktif (belum terbit)", s["active"], "0"),
        ("LS terbit", s["issued"], "0"),
        ("Rata-rata proses (jam)", s["avg_cycle_hours"], "0.0"),
        ("Terbit sesuai SLA", None if s["compliance"] is None else s["compliance"] / 100, "0%"),
        ("LS aktif: SLA aman", s["sla_ok"], "0"),
        ("LS aktif: SLA hampir", s["sla_warning"], "0"),
        ("LS aktif: SLA lewat", s["sla_breach"], "0"),
    ]
    header(ws, 5, ["Indikator", "Nilai"])
    for i, (label, val, fmt_) in enumerate(kpis, 6):
        a, b = ws.cell(row=i, column=1, value=label), ws.cell(row=i, column=2, value="-" if val is None else val)
        b.number_format = fmt_
        b.alignment = Alignment(horizontal="right")
        a.border = b.border = border
    r0 = 6 + len(kpis) + 2
    ws.cell(row=r0 - 1, column=1, value="LS per tahap").font = Font(bold=True, color=NAVY, size=12)
    header(ws, r0, ["Tahap", "Batas SLA (jam)", "Jumlah LS", "Aman", "Hampir", "Lewat"])
    for i, st in enumerate(d["stages"], r0 + 1):
        vals = [st["stage"], st["limit_h"] if st["limit_h"] else "-", st["total"], st["ok"], st["warning"], st["breach"]]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=i, column=j, value=v)
            c.border = border
            if j > 1:
                c.alignment = Alignment(horizontal="center")
    note_row = r0 + len(d["stages"]) + 2
    ws.cell(row=note_row, column=1, value="Pada baris Terbit: Aman = terbit sesuai SLA, Lewat = terbit melebihi SLA di salah satu tahap.").font = Font(italic=True, color="64748B")
    widths(ws, [30, 18, 14, 10, 10, 10])
    landscape(ws)

    # --- Sheet 2: Daftar LS
    ws2 = wb.create_sheet("Daftar LS")
    cols = [("No", 5), ("No. LS", 16), ("No. PI", 16), ("Customer", 30), ("Komoditas", 20), ("Tujuan", 16),
            ("Berat (kg)", 12), ("Petugas", 20), ("Tahap", 20), ("Status SLA", 22), ("Terpakai SLA (%)", 14),
            ("Diajukan", 17), ("Target", 17), ("Terbit", 17), ("Versi", 8)]
    header(ws2, 1, [c for c, _ in cols])
    ws2.row_dimensions[1].height = 30
    widths(ws2, [w for _, w in cols])
    for i, r in enumerate(d["rows"], 1):
        vals = [i, r["no_ls"], r["no_pi"], r["customer"], r["commodity"], r["destination"], r["weight"], r["officer"],
                r["stage"], r["sla_label"], r["sla_pct"], r["submitted"], r["due"], r["issued"], r["version"]]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(row=i + 1, column=j, value=v)
            c.border = border
            c.alignment = Alignment(vertical="center", wrap_text=j in (4, 5))
            if j in (12, 13, 14):
                c.number_format = "dd/mm/yyyy hh:mm"
            elif j == 7:
                c.number_format = "#,##0"
        fill = BUCKET_FILL.get(r["sla_bucket"])
        if fill:
            ws2.cell(row=i + 1, column=10).fill = PatternFill("solid", fgColor=fill)
            ws2.cell(row=i + 1, column=10).font = Font(bold=True, color=BUCKET_COLOR[r["sla_bucket"]])
    ws2.freeze_panes = "C2"
    ws2.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{max(len(d['rows']) + 1, 2)}"
    ws2.print_title_rows = "1:1"
    landscape(ws2)

    # --- Sheet 3: Kinerja Petugas
    ws3 = wb.create_sheet("Kinerja Petugas")
    header(ws3, 1, ["Petugas", "Total LS", "Terbit", "Aktif", "SLA lewat"])
    for i, o in enumerate(d["officers"], 2):
        for j, v in enumerate([o["officer"], o["total"], o["issued"], o["active"], o["breach"]], 1):
            c = ws3.cell(row=i, column=j, value=v)
            c.border = border
            if j > 1:
                c.alignment = Alignment(horizontal="center")
        if o["breach"]:
            ws3.cell(row=i, column=5).font = Font(bold=True, color=BUCKET_COLOR["breach"])
    widths(ws3, [28, 12, 10, 10, 12])
    landscape(ws3)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ----------------------------------------------------------------------------- PDF
def build_pdf(d: dict) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    navy = colors.HexColor("#" + NAVY)
    slate = colors.HexColor("#475569")
    band = colors.HexColor("#F1F5F9")
    W, H = landscape(A4)
    usable = W - 24 * mm

    cell = ParagraphStyle("cell", fontName="Helvetica", fontSize=7.5, leading=9)
    head = ParagraphStyle("head", parent=cell, fontName="Helvetica-Bold", textColor=colors.white)
    h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11, textColor=navy, spaceBefore=10, spaceAfter=4)
    meta = ParagraphStyle("meta", fontName="Helvetica", fontSize=8.5, leading=11, textColor=slate)
    kpi_style = ParagraphStyle("kpi", fontName="Helvetica", fontSize=8, leading=19, textColor=colors.HexColor("#64748B"))

    def P(text, style=cell):
        return Paragraph(escape(str(text)), style)

    def deco(canvas, doc_):
        canvas.saveState()
        canvas.setFillColor(navy)
        canvas.rect(0, H - 16 * mm, W, 16 * mm, stroke=0, fill=1)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 13)
        canvas.drawString(12 * mm, H - 10.5 * mm, d["title"])
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(W - 12 * mm, H - 10.5 * mm, f"Dibuat {_dt(d['generated'])} oleh {d['by']}")
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(12 * mm, 8 * mm, "LS Monitoring & Control Center - VPTI (dokumen internal)")
        canvas.drawRightString(W - 12 * mm, 8 * mm, f"Halaman {doc_.page}")
        canvas.restoreState()

    s = d["summary"]
    story = [Paragraph(escape(d["filters"]), meta), Spacer(1, 6)]

    # KPI
    kp = [
        (str(s["total"]), "Total LS"), (str(s["active"]), "LS aktif"), (str(s["issued"]), "LS terbit"),
        (f"{s['avg_cycle_hours']:.1f}", "Rata-rata proses (jam)"),
        ("-" if s["compliance"] is None else f"{s['compliance']}%", "Terbit sesuai SLA"),
        (str(s["sla_breach"]), "LS aktif SLA lewat"),
    ]
    cells = [[Paragraph(f'<font size="18" color="#{NAVY}"><b>{escape(v)}</b></font><br/>{escape(lbl)}', kpi_style) for v, lbl in kp]]
    kpi = Table(cells, colWidths=[usable / 6] * 6)
    kpi.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), band), ("LINEAFTER", (0, 0), (-2, -1), 5, colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("LEFTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story += [kpi, Spacer(1, 4)]

    def small_table(rows, widths_mm, color_last=False):
        t = Table(rows, colWidths=[w * mm for w in widths_mm], repeatRows=1)
        style = [
            ("BACKGROUND", (0, 0), (-1, 0), navy), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, band]),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ]
        t.setStyle(TableStyle(style))
        return t

    # Tahap + petugas berdampingan
    stage_rows = [[P(h, head) for h in ("Tahap", "Jumlah", "Aman", "Hampir", "Lewat")]]
    stage_rows += [[P(x["stage"]), str(x["total"]), str(x["ok"]), str(x["warning"]), str(x["breach"])] for x in d["stages"]]
    off_rows = [[P(h, head) for h in ("Petugas", "Total", "Terbit", "Aktif", "SLA lewat")]]
    off_rows += [[P(o["officer"]), str(o["total"]), str(o["issued"]), str(o["active"]), str(o["breach"])] for o in d["officers"]]
    left = [Paragraph("LS per tahap", h2), small_table(stage_rows, [46, 18, 18, 18, 18])]
    right = [Paragraph("Kinerja petugas", h2), small_table(off_rows, [54, 18, 18, 18, 22])]
    both = Table([[left, right]], colWidths=[136 * mm, usable - 136 * mm])
    both.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (0, 0), 6 * mm)]))
    story.append(both)

    # Daftar LS
    story.append(Paragraph("Daftar LS", h2))
    if not d["rows"]:
        story.append(Paragraph("Tidak ada data untuk filter ini.", meta))
    else:
        hdr = ["No", "No. LS", "Customer", "Komoditas", "Tahap", "Status SLA", "Petugas", "Diajukan", "Target", "Terbit"]
        widths = [8, 26, 40, 26, 30, 32, 26, 27, 27, 27]
        data = [[P(h, head) for h in hdr]]
        for i, r in enumerate(d["rows"], 1):
            col = BUCKET_COLOR.get(r["sla_bucket"], "475569")
            sla = f'<font color="#{col}"><b>{escape(r["sla_label"])}</b></font>' + (f" ({r['sla_pct']}%)" if r["sla_pct"] is not None else "")
            data.append([str(i), P(r["no_ls"]), P(r["customer"]), P(r["commodity"]), P(r["stage"]), Paragraph(sla, cell),
                         P(r["officer"]), P(_dt(r["submitted"])), P(_dt(r["due"])), P(_dt(r["issued"]))])
        t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), navy), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, band]),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#E2E8F0")),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm, topMargin=22 * mm, bottomMargin=14 * mm,
                            title=d["title"], author="VPTI LS Monitoring")
    doc.build(story, onFirstPage=deco, onLaterPages=deco)
    return buf.getvalue()
