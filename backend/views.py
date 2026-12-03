from datetime import datetime
from sla import sla_info

def iso(d):
    return d.isoformat() if d else None

def ls_row(l, now=None):
    now = now or datetime.now()
    return {"id": l.id, "ls_number": l.ls_number, "pi_number": l.pi.pi_number, "customer": l.pi.customer,
            "commodity": l.pi.commodity, "stage": l.stage, "officer": l.officer,
            "submitted_at": iso(l.submitted_at), "due_at": iso(l.due_at), "issued_at": iso(l.issued_at),
            "stage_entered_at": iso(l.stage_entered_at), "weight_kg": l.weight_kg,
            "destination": l.destination, "version": l.version,
            "overdue": l.stage != "Terbit" and l.due_at < now, "sla": sla_info(l, now)}
