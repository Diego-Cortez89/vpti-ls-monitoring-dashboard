from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from database import get_db
from models import User, AuditLog
from security import (verify_password, create_token, current_user, require_roles, hash_password,
                      validate_password, check_lock, register_fail, clear_fail)
from services import audit
from views import iso

router = APIRouter(prefix="/api")
Role = Literal["admin", "supervisor", "verifikator", "viewer"]

class UserIn(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    full_name: str = Field(min_length=2, max_length=100)
    role: Role
    password: str

class UserPatch(BaseModel):
    full_name: Optional[str] = None
    role: Optional[Role] = None
    active: Optional[bool] = None
    password: Optional[str] = None

class PasswordIn(BaseModel):
    old_password: str
    new_password: str

def user_dict(u):
    return {"id": u.id, "username": u.username, "full_name": u.full_name, "role": u.role, "active": u.active}

@router.post("/auth/login")
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    key = form.username.lower()
    check_lock(key)
    u = db.query(User).filter_by(username=form.username, active=True).first()
    if not u or not verify_password(form.password, u.password_hash):
        register_fail(key)
        ip = request.client.host if request.client else "-"
        audit(db, form.username, "LOGIN_GAGAL", detail=f"ip={ip}", commit=True)
        raise HTTPException(401, "Username atau password salah")
    clear_fail(key)
    audit(db, u.username, "LOGIN", commit=True)
    return {"access_token": create_token(u), "token_type": "bearer", "user": user_dict(u)}

@router.get("/auth/me")
def me(u: User = Depends(current_user)):
    return user_dict(u)

@router.post("/auth/change-password")
def change_password(body: PasswordIn, db: Session = Depends(get_db), u: User = Depends(current_user)):
    if not verify_password(body.old_password, u.password_hash):
        raise HTTPException(400, "Password lama salah")
    validate_password(body.new_password)
    u.password_hash = hash_password(body.new_password)
    audit(db, u.username, "PASSWORD_CHANGE", "User", u.id)
    db.commit()
    return {"message": "Password diubah"}

@router.get("/users")
def users(db: Session = Depends(get_db), _=Depends(require_roles("admin"))):
    return [user_dict(u) for u in db.query(User).order_by(User.id).all()]

@router.post("/users", status_code=201)
def create_user(body: UserIn, db: Session = Depends(get_db), admin: User = Depends(require_roles("admin"))):
    if db.query(User).filter_by(username=body.username).first():
        raise HTTPException(409, "Username sudah dipakai")
    validate_password(body.password)
    u = User(username=body.username, full_name=body.full_name, role=body.role, password_hash=hash_password(body.password))
    db.add(u)
    db.flush()
    audit(db, admin.username, "USER_CREATE", "User", u.id, f"{u.username} ({u.role})")
    db.commit()
    return user_dict(u)

@router.patch("/users/{uid}")
def patch_user(uid: int, body: UserPatch, db: Session = Depends(get_db), admin: User = Depends(require_roles("admin"))):
    u = db.get(User, uid)
    if not u:
        raise HTTPException(404, "User tidak ditemukan")
    if u.id == admin.id and (body.active is False or (body.role and body.role != "admin")):
        raise HTTPException(409, "Tidak dapat menonaktifkan atau menurunkan role akun sendiri")
    changes = []
    if body.full_name:
        u.full_name = body.full_name; changes.append("nama")
    if body.role:
        u.role = body.role; changes.append(f"role={body.role}")
    if body.active is not None:
        u.active = body.active; changes.append(f"active={body.active}")
    if body.password:
        validate_password(body.password)
        u.password_hash = hash_password(body.password); changes.append("reset password")
    audit(db, admin.username, "USER_UPDATE", "User", u.id, ", ".join(changes))
    db.commit()
    return user_dict(u)

@router.get("/audit")
def audit_logs(limit: int = Query(50, le=500), db: Session = Depends(get_db),
               _=Depends(require_roles("admin", "supervisor"))):
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(limit).all()
    return [{"user": r.user, "action": r.action, "entity": r.entity, "entity_id": r.entity_id,
             "detail": r.detail, "at": iso(r.created_at)} for r in rows]
