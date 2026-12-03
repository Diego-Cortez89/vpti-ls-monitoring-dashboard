from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from database import Base

STAGES = [
    "Pengajuan", "Verifikasi Dokumen", "Verifikasi Fisik", "Laporan Lapangan",
    "Verifikasi Final", "Revisi", "Menunggu Approval", "Terbit",
]

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False)  # admin | supervisor | verifikator | viewer
    password_hash = Column(String(200), nullable=False)
    active = Column(Boolean, default=True)

class PI(Base):
    __tablename__ = "pi"
    id = Column(Integer, primary_key=True)
    pi_number = Column(String(30), unique=True, nullable=False)
    customer = Column(String(100), nullable=False)
    commodity = Column(String(100), nullable=False)
    ls_list = relationship("LS", back_populates="pi")

class LS(Base):
    __tablename__ = "ls"
    id = Column(Integer, primary_key=True)
    ls_number = Column(String(30), unique=True, nullable=False)
    pi_id = Column(Integer, ForeignKey("pi.id"), nullable=False)
    stage = Column(String(30), nullable=False, index=True)
    prev_stage = Column(String(30))  # tahap sebelum masuk Revisi
    officer = Column(String(100))
    submitted_at = Column(DateTime, nullable=False)
    due_at = Column(DateTime, nullable=False)
    issued_at = Column(DateTime)
    stage_entered_at = Column(DateTime)
    weight_kg = Column(Integer, default=0)
    destination = Column(String(100), default="")
    version = Column(Integer, default=1)
    pi = relationship("PI", back_populates="ls_list")
    documents = relationship("Document", cascade="all, delete-orphan", order_by="Document.id")
    inspections = relationship("Inspection", cascade="all, delete-orphan", order_by="Inspection.id")
    revisions = relationship("Revision", cascade="all, delete-orphan", order_by="Revision.id")
    history = relationship("StageHistory", cascade="all, delete-orphan", order_by="StageHistory.id")
    versions = relationship("LSVersion", cascade="all, delete-orphan", order_by="LSVersion.id")
    attachments = relationship("Attachment", cascade="all, delete-orphan", order_by="Attachment.id")

class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    ls_id = Column(Integer, ForeignKey("ls.id"), nullable=False)
    name = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False)  # Menunggu | Valid | Ditolak
    note = Column(Text)
    verified_by = Column(String(50))
    verified_at = Column(DateTime)

class Inspection(Base):
    __tablename__ = "inspections"
    id = Column(Integer, primary_key=True)
    ls_id = Column(Integer, ForeignKey("ls.id"), nullable=False)
    kind = Column(String(30), nullable=False)  # Fisik | Laporan Lapangan
    inspector = Column(String(100))
    inspected_at = Column(DateTime)
    result = Column(String(30))
    notes = Column(Text)

class Revision(Base):
    __tablename__ = "revisions"
    id = Column(Integer, primary_key=True)
    ls_id = Column(Integer, ForeignKey("ls.id"), nullable=False)
    field = Column(String(50), nullable=False)
    old_value = Column(String(100))
    new_value = Column(String(100))
    reason = Column(Text)
    status = Column(String(20), nullable=False)  # Diajukan | Disetujui | Ditolak
    requested_by = Column(String(50))
    requested_at = Column(DateTime, default=datetime.now)
    decided_by = Column(String(50))
    decided_at = Column(DateTime)
    decision_note = Column(Text)

class StageHistory(Base):
    __tablename__ = "stage_history"
    id = Column(Integer, primary_key=True)
    ls_id = Column(Integer, ForeignKey("ls.id"), nullable=False)
    from_stage = Column(String(30))
    to_stage = Column(String(30), nullable=False)
    by_user = Column(String(50))
    note = Column(Text)
    at = Column(DateTime, default=datetime.now)

class LSVersion(Base):
    __tablename__ = "ls_versions"
    id = Column(Integer, primary_key=True)
    ls_id = Column(Integer, ForeignKey("ls.id"), nullable=False)
    version = Column(Integer, nullable=False)
    snapshot = Column(Text, nullable=False)  # JSON
    changed_by = Column(String(50))
    reason = Column(Text)
    at = Column(DateTime, default=datetime.now)

class Attachment(Base):
    __tablename__ = "attachments"
    id = Column(Integer, primary_key=True)
    ls_id = Column(Integer, ForeignKey("ls.id"), nullable=False)
    kind = Column(String(50))
    filename = Column(String(200), nullable=False)
    stored_name = Column(String(100), nullable=False)
    size = Column(Integer)
    uploaded_by = Column(String(50))
    uploaded_at = Column(DateTime, default=datetime.now)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    target_role = Column(String(20))
    target_user = Column(String(50))
    message = Column(Text, nullable=False)
    ls_id = Column(Integer)
    level = Column(String(10), default="info")  # info | warning | danger
    dedupe_key = Column(String(120), index=True)
    created_at = Column(DateTime, default=datetime.now)

class NotificationRead(Base):
    __tablename__ = "notification_reads"
    id = Column(Integer, primary_key=True)
    notification_id = Column(Integer, ForeignKey("notifications.id"), nullable=False)
    username = Column(String(50), nullable=False)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True)
    user = Column(String(50))
    action = Column(String(40), nullable=False)
    entity = Column(String(30))
    entity_id = Column(Integer)
    detail = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
