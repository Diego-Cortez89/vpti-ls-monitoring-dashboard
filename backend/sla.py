from datetime import datetime
from sqlalchemy.orm import joinedload
from config import SLA_HOURS
from models import LS
from services import notify

def sla_info(ls, now=None):
    """Status SLA tahap berjalan: ok (<80%), warning (80-100%), breach (>100%)."""
    if ls.stage not in SLA_HOURS:
        return None
    now = now or datetime.now()
    since = ls.stage_entered_at or ls.submitted_at
    elapsed = (now - since).total_seconds() / 3600
    limit = SLA_HOURS[ls.stage]
    pct = elapsed / limit
    status = "breach" if pct > 1 else "warning" if pct >= 0.8 else "ok"
    return {"status": status, "elapsed_h": round(elapsed, 1), "limit_h": limit, "pct": round(pct * 100)}

def sla_met(ls):
    """True bila setiap tahap yang sudah dilalui selesai dalam batas SLA tahap itu.
    Lama tahap = selisih waktu masuk tahap dengan waktu masuk tahap berikutnya (dari riwayat).
    None bila riwayat belum cukup untuk dinilai."""
    hist = sorted(ls.history, key=lambda h: h.at)
    if len(hist) < 2:
        return None
    for cur, nxt in zip(hist, hist[1:]):
        limit = SLA_HOURS.get(cur.to_stage)
        if limit and (nxt.at - cur.at).total_seconds() / 3600 > limit:
            return False
    return True

def issued_on_time(ls):
    """LS terbit dianggap sesuai SLA bila tidak ada tahap yang melewati batasnya.
    Cadangan bila riwayat kosong: terbit sebelum due_at."""
    met = sla_met(ls)
    if met is not None:
        return met
    return bool(ls.issued_at and ls.due_at and ls.issued_at <= ls.due_at)

def scan_sla(db):
    """Buat notifikasi untuk LS yang hampir/melewati SLA (tanpa duplikat)."""
    now, created = datetime.now(), 0
    for l in db.query(LS).options(joinedload(LS.pi)).filter(LS.stage != "Terbit").all():
        info = sla_info(l, now)
        if not info or info["status"] == "ok":
            continue
        since = l.stage_entered_at or l.submitted_at
        key = f"sla:{l.id}:{l.stage}:{info['status']}:{since:%Y%m%d%H%M%S}"
        if info["status"] == "breach":
            msg = f"SLA terlampaui: {l.ls_number} di tahap {l.stage} ({info['elapsed_h']} jam, batas {info['limit_h']} jam)"
            n = notify(db, msg, l.id, role="supervisor", level="danger", key=key)
        else:
            msg = f"SLA hampir habis: {l.ls_number} di tahap {l.stage} ({info['pct']}% dari batas)"
            n = notify(db, msg, l.id, role="verifikator", level="warning", key=key)
        created += 1 if n else 0
    db.commit()
    return created
