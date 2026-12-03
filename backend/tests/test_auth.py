def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["db"] == "ok"

def test_login_wrong_password(client):
    r = client.post("/api/auth/login", data={"username": "admin", "password": "salah"})
    assert r.status_code == 401

def test_requires_token(client):
    assert client.get("/api/ls").status_code == 401

def test_lockout_after_failures(client):
    for _ in range(5):
        assert client.post("/api/auth/login", data={"username": "ghost", "password": "x"}).status_code == 401
    assert client.post("/api/auth/login", data={"username": "ghost", "password": "x"}).status_code == 429

def test_rbac_users_admin_only(client, H):
    assert client.get("/api/users", headers=H["admin"]).status_code == 200
    for role in ("supervisor", "verifikator", "viewer"):
        assert client.get("/api/users", headers=H[role]).status_code == 403

def test_create_user_password_policy(client, H):
    body = {"username": "baru1", "full_name": "User Baru", "role": "viewer", "password": "abc"}
    assert client.post("/api/users", json=body, headers=H["admin"]).status_code == 422
    body["password"] = "abcd1234"
    assert client.post("/api/users", json=body, headers=H["admin"]).status_code == 201
    assert client.post("/api/users", json=body, headers=H["admin"]).status_code == 409
