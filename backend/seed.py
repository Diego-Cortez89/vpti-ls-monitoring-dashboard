import random
from datetime import datetime, timedelta
from config import SEED_DEMO, INITIAL_ADMIN_PASSWORD
from models import *
from security import hash_password
from services import add_version

PATH = ["Pengajuan", "Verifikasi Dokumen", "Verifikasi Fisik", "Laporan Lapangan",
        "Verifikasi Final", "Menunggu Approval", "Terbit"]
CUSTOMERS = ["PT Nusa Baja", "PT Samudra Kimia", "CV Mitra Logam", "PT Cakrawala Energi", "PT Bumi Agro", "PT Lintas Mesin"]
COMMODITIES = ["Besi Baja", "Bahan Kimia", "Tembaga", "Peralatan Listrik", "Pupuk", "Mesin Industri"]
OFFICERS = ["Andi Pratama", "Siti Rahma", "Budi Santoso", "Dewi Lestari"]
DESTS = ["Singapura", "Malaysia", "Jepang", "Korea Selatan", "Thailand", "Vietnam"]
DOCS = ["Invoice", "Packing List", "Sertifikat Asal"]

def bootstrap(db):
    if db.query(User).count():
        return
    if SEED_DEMO:
        seed_demo(db)
        return
    if not INITIAL_ADMIN_PASSWORD:
        raise RuntimeError("SEED_DEMO=0: set INITIAL_ADMIN_PASSWORD untuk membuat akun admin awal")
    db.add(User(username="admin", full_name="Administrator", role="admin", password_hash=hash_password(INITIAL_ADMIN_PASSWORD)))
    db.commit()

def seed_demo(db):
    db.add_all([
        User(username="admin", full_name="Administrator", role="admin", password_hash=hash_password("admin123")),
        User(username="supervisor", full_name="Rina Supervisor", role="supervisor", password_hash=hash_password("super123")),
        User(username="verifikator", full_name="Andi Pratama", role="verifikator", password_hash=hash_password("verif123")),
        User(username="viewer", full_name="Pengamat", role="viewer", password_hash=hash_password("viewer123")),
    ])
    random.seed(7)
    now = datetime.now()
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    mins_today = max(int((now - midnight).total_seconds() // 60), 60)
    first = STAGES[:-1]
    weights = [3, 4, 4, 3, 3, 2, 3, 8]
    approved_demo = 0
    for i in range(1, 31):
        stage = first[(i - 1) % len(first)] if i <= 8 else random.choices(STAGES, weights)[0]
        if stage == "Revisi":
            prev = random.choice(PATH[1:5])
            chain, pos = PATH[:PATH.index(prev) + 1] + ["Revisi"], PATH.index(prev)
        else:
            chain, pos = PATH[:PATH.index(stage) + 1], PATH.index(stage)
        sub = (midnight + timedelta(minutes=random.randint(0, max(mins_today // 2, 1)))) if i <= 8 \
            else now - timedelta(days=random.randint(1, 12), hours=random.randint(0, 8))
        if len(chain) == 1:
            entered = sub
        else:
            entered = sub + (now - sub) * random.uniform(0.4, 0.95) if i <= 8 else \
                max(now - timedelta(hours=random.uniform(0.5, 50)), sub + timedelta(minutes=20 * len(chain)))
            entered = min(entered, now - timedelta(minutes=1))
        pi = PI(pi_number=f"PI-2026-{i:04d}", customer=random.choice(CUSTOMERS), commodity=random.choice(COMMODITIES))
        w = random.randint(5, 400) * 10
        ls = LS(ls_number=f"LS-2026-{i:04d}", pi=pi, stage=stage, prev_stage=chain[-2] if stage == "Revisi" else None,
                officer=random.choice(OFFICERS), submitted_at=sub, due_at=sub + timedelta(days=5),
                stage_entered_at=entered, weight_kg=w, destination=random.choice(DESTS), version=1,
                issued_at=entered if stage == "Terbit" else None)
        db.add(ls)
        db.flush()
        db.add(StageHistory(ls_id=ls.id, from_stage=None, to_stage="Pengajuan", by_user="system", at=sub))
        for k in range(1, len(chain)):
            t = sub + (entered - sub) * k / (len(chain) - 1)
            by = "supervisor" if chain[k] == "Terbit" else "verifikator"
            db.add(StageHistory(ls_id=ls.id, from_stage=chain[k - 1], to_stage=chain[k], by_user=by, at=t))
        for d in DOCS:
            st = "Menunggu" if pos == 0 else random.choice(["Valid", "Valid", "Menunggu", "Ditolak"]) if pos == 1 else "Valid"
            ls.documents.append(Document(name=d, status=st, verified_by=None if st == "Menunggu" else "verifikator"))
        if pos >= 3:
            ls.inspections.append(Inspection(kind="Fisik", inspector=ls.officer, inspected_at=sub + timedelta(hours=6), result="Sesuai", notes="Barang sesuai dokumen"))
        if pos >= 4:
            ls.inspections.append(Inspection(kind="Laporan Lapangan", inspector=ls.officer, inspected_at=sub + timedelta(hours=10), result="Lengkap", notes="Laporan lapangan lengkap"))
        add_version(db, ls, "system", "Data awal")
        if stage == "Revisi":
            ls.revisions.append(Revision(field="weight_kg", old_value=str(w), new_value=str(w + 50), reason="Koreksi berat sesuai timbangan",
                                         status="Diajukan", requested_by="verifikator", requested_at=entered))
        elif stage == "Terbit" and approved_demo < 2:
            approved_demo += 1
            ls.revisions.append(Revision(field="weight_kg", old_value=str(w), new_value=str(w + 30), reason="Koreksi berat",
                                         status="Disetujui", requested_by="verifikator", requested_at=sub + timedelta(hours=3),
                                         decided_by="supervisor", decided_at=sub + timedelta(hours=4)))
            ls.weight_kg, ls.version = w + 30, 2
            add_version(db, ls, "supervisor", "weight_kg: koreksi berat")
    db.commit()
