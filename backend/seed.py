import random
from datetime import datetime, timedelta
from config import SEED_DEMO, SLA_HOURS
from vault_client import get_secret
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

LATE_RATIO = 0.15  # porsi LS terbit demo yang melewati SLA di salah satu tahap

def _gaps(chain, late=False):
    """Lama tiap tahap yang sudah selesai, sebagai fraksi dari batas SLA tahap itu.
    Normal: 25-90% batas. Terlambat: satu tahap 115-180% batas."""
    done = chain[:-1]
    fr = [random.uniform(0.25, 0.9) for _ in done]
    if late and done:
        fr[random.randrange(len(done))] = random.uniform(1.15, 1.8)
    return [timedelta(hours=SLA_HOURS[s] * f) for s, f in zip(done, fr)]

DEMO_ROLES = [("admin", "Administrator"), ("supervisor", "Rina Supervisor"),
              ("verifikator", "Andi Pratama"), ("viewer", "Pengamat")]

def _credentials(role):
    """Username & password diambil dari Vault (atau env saat dev), tidak ada di kode."""
    u, p = get_secret(f"{role}_username"), get_secret(f"{role}_password")
    if not u or not p:
        raise RuntimeError(f"Kredensial '{role}' belum ada di Vault. Jalankan: python scripts/vault_init.py")
    return u, p

def bootstrap(db):
    if db.query(User).count():
        return
    if SEED_DEMO:
        seed_demo(db)
        return
    u, p = _credentials("admin")
    db.add(User(username=u, full_name="Administrator", role="admin", password_hash=hash_password(p)))
    db.commit()

def seed_demo(db):
    creds = {r: _credentials(r) for r, _ in DEMO_ROLES}
    db.add_all([User(username=creds[r][0], full_name=n, role=r, password_hash=hash_password(creds[r][1]))
                for r, n in DEMO_ROLES])
    U_SUP, U_VER = creds["supervisor"][0], creds["verifikator"][0]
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
        if i <= 8:  # pengajuan hari ini
            sub = midnight + timedelta(minutes=random.randint(0, max(mins_today // 2, 1)))
            entered = sub if len(chain) == 1 else min(sub + (now - sub) * random.uniform(0.4, 0.95), now - timedelta(minutes=1))
            gaps = None
        else:
            gaps = _gaps(chain, late=(stage == "Terbit" and random.random() < LATE_RATIO))
            if stage == "Terbit":
                entered = now - timedelta(hours=random.uniform(2, 24 * 12))
            else:  # sebaran status SLA tahap berjalan: ~55% aman, ~25% hampir, ~20% lewat
                r = random.random()
                frac = random.uniform(0.1, 0.75) if r < 0.55 else random.uniform(0.82, 0.98) if r < 0.8 else random.uniform(1.1, 2.2)
                entered = now - timedelta(hours=SLA_HOURS[stage] * frac)
            sub = entered - sum(gaps, timedelta())
            if gaps and sub >= midnight:  # LS lama: pengajuannya sebelum hari ini
                extra = (sub - midnight) + timedelta(minutes=random.randint(30, 600))
                gaps[0] += extra
                sub -= extra
        pi = PI(pi_number=f"PI-2026-{i:04d}", customer=random.choice(CUSTOMERS), commodity=random.choice(COMMODITIES))
        w = random.randint(5, 400) * 10
        ls = LS(ls_number=f"LS-2026-{i:04d}", pi=pi, stage=stage, prev_stage=chain[-2] if stage == "Revisi" else None,
                officer=random.choice(OFFICERS), submitted_at=sub, due_at=sub + timedelta(hours=random.choice((72, 96, 120))),
                stage_entered_at=entered, weight_kg=w, destination=random.choice(DESTS), version=1,
                issued_at=entered if stage == "Terbit" else None)
        db.add(ls)
        db.flush()
        db.add(StageHistory(ls_id=ls.id, from_stage=None, to_stage="Pengajuan", by_user="system", at=sub))
        for k in range(1, len(chain)):
            t = sub + sum(gaps[:k], timedelta()) if gaps is not None else sub + (entered - sub) * k / (len(chain) - 1)
            by = U_SUP if chain[k] == "Terbit" else U_VER
            db.add(StageHistory(ls_id=ls.id, from_stage=chain[k - 1], to_stage=chain[k], by_user=by, at=t))
        for d in DOCS:
            st = "Menunggu" if pos == 0 else random.choice(["Valid", "Valid", "Menunggu", "Ditolak"]) if pos == 1 else "Valid"
            ls.documents.append(Document(name=d, status=st, verified_by=None if st == "Menunggu" else U_VER))
        if pos >= 3:
            ls.inspections.append(Inspection(kind="Fisik", inspector=ls.officer, inspected_at=sub + timedelta(hours=6), result="Sesuai", notes="Barang sesuai dokumen"))
        if pos >= 4:
            ls.inspections.append(Inspection(kind="Laporan Lapangan", inspector=ls.officer, inspected_at=sub + timedelta(hours=10), result="Lengkap", notes="Laporan lapangan lengkap"))
        add_version(db, ls, "system", "Data awal")
        if stage == "Revisi":
            ls.revisions.append(Revision(field="weight_kg", old_value=str(w), new_value=str(w + 50), reason="Koreksi berat sesuai timbangan",
                                         status="Diajukan", requested_by=U_VER, requested_at=entered))
        elif stage == "Terbit" and approved_demo < 2:
            approved_demo += 1
            ls.revisions.append(Revision(field="weight_kg", old_value=str(w), new_value=str(w + 30), reason="Koreksi berat",
                                         status="Disetujui", requested_by=U_VER, requested_at=sub + timedelta(hours=3),
                                         decided_by=U_SUP, decided_at=sub + timedelta(hours=4)))
            ls.weight_kg, ls.version = w + 30, 2
            add_version(db, ls, U_SUP, "weight_kg: koreksi berat")
    db.commit()
