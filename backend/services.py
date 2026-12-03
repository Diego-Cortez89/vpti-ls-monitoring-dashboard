import json
from datetime import datetime
from models import StageHistory, LSVersion, Notification, AuditLog

def audit(db, user, action, entity=None, entity_id=None, detail=None, commit=False):
    db.add(AuditLog(user=user, action=action, entity=entity, entity_id=entity_id, detail=detail))
    if commit:
        db.commit()

def notify(db, message, ls_id=None, role=None, user=None, level="info", key=None):
    if key and db.query(Notification).filter_by(dedupe_key=key).first():
        return None
    n = Notification(message=message, ls_id=ls_id, target_role=role, target_user=user, level=level, dedupe_key=key)
    db.add(n)
    db.flush()
    return n

def set_stage(db, ls, to, user, note=None):
    db.add(StageHistory(ls_id=ls.id, from_stage=ls.stage, to_stage=to, by_user=user, note=note))
    ls.stage = to
    ls.stage_entered_at = datetime.now()

def snapshot(ls):
    return {"weight_kg": ls.weight_kg, "destination": ls.destination, "commodity": ls.pi.commodity}

def add_version(db, ls, user, reason):
    db.add(LSVersion(ls_id=ls.id, version=ls.version, snapshot=json.dumps(snapshot(ls)),
                     changed_by=user, reason=reason))
