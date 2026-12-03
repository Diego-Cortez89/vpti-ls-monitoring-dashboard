import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Ganti ke PostgreSQL saat deployment, contoh:
# DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/vpti_ls
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./vpti_ls.db")
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
