from collections import Counter, defaultdict
from datetime import datetime, time, date, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload
from config import SLA_HOURS
from database import get_db
from models import LS, STAGES, Notification, NotificationRead, Revision, User
from security import current_user, require_roles
from sla import sla_info, scan_sla, issued_on_time
from views import ls_row, iso

router = APIRouter(prefix="/api")

@router.get("/dashboard/summary")
def summary(db: Session = Depends(get_db), _=Depends(current_user)):
    now = datetime.now()
    start = datetime.combine(now.date(), time.min)
    count = lambda *f: db.query(func.count(LS.id)).filter(*f).scalar()
    by_stage = dict(db.query(LS.stage, func.count(LS.id)).group_by(LS.stage).all())
    active = db.query(LS).filter(LS.stage != "Terbit").all()
    sla = Counter(sla_info(l, now)["status"] for l in active)
    issued_ls = db.query(LS).options(joinedload(LS.history)).filter(LS.stage == "Terbit").all()
    ontime = sum(1 for l in issued_ls if issued_on_time(l))
    return {
        "total": count(), "today": count(LS.submitted_at >= start), "issued_today": count(LS.issued_at >= start),
        "overdue": count(LS.stage != "Terbit", LS.due_at < now), "pending_approval": count(LS.stage == "Menunggu Approval"),
        "pending_revisions": db.query(func.count(Revision.id)).filter(Revision.status == "Diajukan").scalar(),
        "sla": {k: sla.get(k, 0) for k in ("ok", "warning", "breach")},
        "issued": {"ontime": ontime, "late": len(issued_ls) - ontime},
        "stages": [{"stage": s, "count": by_stage.get(s, 0)} for s in STAGES],
    }

@router.get("/sla/overview")
def sla_overview(db: Session = Depends(get_db), _=Depends(current_user)):
    now = datetime.now()
    per = {s: Counter() for s in SLA_HOURS}
    items = []
    for l in db.query(LS).options(joinedload(LS.pi)).filter(LS.stage != "Terbit").all():
        info = sla_info(l, now)
        per[l.stage][info["status"]] += 1
        if info["status"] != "ok":
            items.append(ls_row(l, now))
    items.sort(key=lambda x: -x["sla"]["pct"])
    stages = [{"stage": s, "limit_h": h, **{k: per[s].get(k, 0) for k in ("ok", "warning", "breach")}} for s, h in SLA_HOURS.items()]
    return {"stages": stages, "items": items}

@router.post("/sla/scan")
def sla_scan(db: Session = Depends(get_db), _=Depends(require_roles("admin", "supervisor"))):
    return {"created": scan_sla(db)}

@router.get("/stats")
def stats(db: Session = Depends(get_db), _=Depends(current_user)):
    now = datetime.now()
    rows = db.query(LS).options(joinedload(LS.pi), joinedload(LS.history)).all()
    today = now.date()
    days = [today - timedelta(days=i) for i in range(13, -1, -1)]
    sub = Counter(l.submitted_at.date() for l in rows)
    iss = Counter(l.issued_at.date() for l in rows if l.issued_at)
    done = [l for l in rows if l.issued_at]
    avg = round(sum((l.issued_at - l.submitted_at).total_seconds() for l in done) / 3600 / len(done), 1) if done else 0
    comp = round(100 * sum(1 for l in done if issued_on_time(l)) / len(done)) if done else None
    off = defaultdict(lambda: {"total": 0, "issued": 0, "breach": 0})
    cust = Counter()
    for l in rows:
        o = off[l.officer or "-"]
        o["total"] += 1
        o["issued"] += 1 if l.issued_at else 0
        info = sla_info(l, now)
        o["breach"] += 1 if info and info["status"] == "breach" else 0
        cust[l.pi.customer] += 1
    return {
        "total": len(rows), "issued": len(done), "avg_cycle_hours": avg, "sla_compliance": comp,
        "throughput": [{"date": d.isoformat(), "submitted": sub[d], "issued": iss[d]} for d in days],
        "by_officer": [{"officer": k, **v} for k, v in sorted(off.items(), key=lambda kv: -kv[1]["total"])],
        "top_customers": [{"customer": k, "count": v} for k, v in cust.most_common(5)],
    }

# ---------- Notifikasi ----------
def _mine(q, user):
    return q.filter(or_(Notification.target_user == user.username, Notification.target_role == user.role))

@router.get("/notifications")
def notifications(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = _mine(db.query(Notification), user).order_by(Notification.id.desc()).limit(30).all()
    read = {r.notification_id for r in db.query(NotificationRead).filter_by(username=user.username).all()}
    items = [{"id": n.id, "message": n.message, "ls_id": n.ls_id, "level": n.level,
              "at": iso(n.created_at), "read": n.id in read} for n in rows]
    return {"unread": sum(1 for i in items if not i["read"]), "items": items}

def _mark(db, user, ids):
    have = {r.notification_id for r in db.query(NotificationRead).filter_by(username=user.username).all()}
    for i in ids:
        if i not in have:
            db.add(NotificationRead(notification_id=i, username=user.username))
    db.commit()

@router.post("/notifications/read-all")
def read_all(db: Session = Depends(get_db), user: User = Depends(current_user)):
    _mark(db, user, [n.id for n in _mine(db.query(Notification), user).all()])
    return {"message": "ok"}

@router.post("/notifications/{nid}/read")
def read_one(nid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    _mark(db, user, [nid])
    return {"message": "ok"}
