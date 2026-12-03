import hashlib, hmac, secrets, time, re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from config import JWT_SECRET
from database import get_db
from models import User

oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
MAX_FAILS, LOCK_SECONDS = 5, 300
_fails = defaultdict(list)

def hash_password(pw: str) -> str:
    salt = secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200_000).hex()
    return f"{salt}${h}"

def verify_password(pw: str, stored: str) -> bool:
    salt, h = stored.split("$")
    for rounds in (200_000, 100_000):  # kompatibel dengan hash Phase 1
        c = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), rounds).hex()
        if hmac.compare_digest(c, h):
            return True
    return False

def validate_password(pw: str):
    if len(pw) < 8 or not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        raise HTTPException(422, "Password minimal 8 karakter dan mengandung huruf serta angka")

def check_lock(key: str):
    now = time.time()
    _fails[key] = [t for t in _fails[key] if now - t < LOCK_SECONDS]
    if len(_fails[key]) >= MAX_FAILS:
        raise HTTPException(429, "Terlalu banyak percobaan gagal. Coba lagi dalam 5 menit.")

def register_fail(key: str): _fails[key].append(time.time())
def clear_fail(key: str): _fails.pop(key, None)

def create_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": user.username, "role": user.role, "iat": now, "exp": now + timedelta(hours=8)}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def current_user(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> User:
    try:
        username = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])["sub"]
    except jwt.PyJWTError:
        raise HTTPException(401, "Token tidak valid")
    user = db.query(User).filter_by(username=username, active=True).first()
    if not user:
        raise HTTPException(401, "User tidak aktif")
    return user

def require_roles(*roles):
    def dep(user: User = Depends(current_user)):
        if user.role not in roles:
            raise HTTPException(403, "Akses ditolak")
        return user
    return dep
