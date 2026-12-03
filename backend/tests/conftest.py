import os, sys, pathlib
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_DB = ROOT / "test_vpti.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["UPLOAD_DIR"] = str(ROOT / "test_uploads")
os.environ["SEED_DEMO"] = "1"
os.environ["ENV"] = "development"

from fastapi.testclient import TestClient  # noqa: E402
import main  # noqa: E402

CRED = {"admin": "admin123", "supervisor": "super123", "verifikator": "verif123", "viewer": "viewer123"}

@pytest.fixture(scope="session")
def client():
    with TestClient(main.app) as c:
        yield c

@pytest.fixture(scope="session")
def H(client):
    out = {}
    for u, p in CRED.items():
        r = client.post("/api/auth/login", data={"username": u, "password": p})
        assert r.status_code == 200, r.text
        out[u] = {"Authorization": f"Bearer {r.json()['access_token']}"}
    return out

def ls_in_stage(client, H, stage, n=0):
    rows = client.get("/api/ls", params={"stage": stage}, headers=H["admin"]).json()
    assert len(rows) > n, f"seed tidak punya LS tahap {stage}"
    return rows[n]["id"]
