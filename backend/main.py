import asyncio, logging, time
from contextlib import asynccontextmanager, suppress
from fastapi import FastAPI, Depends, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
import config
from database import Base, engine, get_db, SessionLocal
from routers import auth_users, exports, ls, monitoring, reports
from seed import bootstrap
from sla import scan_sla

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("vpti")

def _scan():
    with SessionLocal() as db:
        return scan_sla(db)

async def sla_loop():
    while True:
        await asyncio.sleep(config.SLA_SCAN_SECONDS)
        try:
            n = await asyncio.to_thread(_scan)
            log.info("SLA scan selesai, notifikasi baru: %s", n)
        except Exception:
            log.exception("SLA scan gagal")

@asynccontextmanager
async def lifespan(app):
    if config.ENV == "production" and (config.JWT_SECRET == config.DEFAULT_SECRET or len(config.JWT_SECRET) < 32):
        raise RuntimeError("Produksi: JWT_SECRET wajib diganti (minimal 32 karakter)")
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        bootstrap(db)
    await asyncio.to_thread(_scan)
    task = asyncio.create_task(sla_loop())
    log.info("VPTI LS Monitoring siap (ENV=%s)", config.ENV)
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task

app = FastAPI(title="VPTI LS Monitoring API", version="1.0.0", lifespan=lifespan,
              docs_url="/docs" if config.ENABLE_DOCS else None,
              redoc_url=None, openapi_url="/openapi.json" if config.ENABLE_DOCS else None)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])

@app.middleware("http")
async def security_and_logging(request: Request, call_next):
    start = time.time()
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith("/api"):
        resp.headers["Cache-Control"] = "no-store"
    if request.url.path != "/api/health":
        log.info("%s %s -> %s (%.0f ms)", request.method, request.url.path, resp.status_code, (time.time() - start) * 1000)
    return resp

@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception("Unhandled error on %s", request.url.path)
    return JSONResponse({"detail": "Terjadi kesalahan pada server"}, status_code=500)

for r in (auth_users.router, ls.router, monitoring.router, reports.router, exports.router):
    app.include_router(r)

@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("select 1"))
    except Exception:
        return JSONResponse({"status": "error", "db": "down"}, status_code=503)
    return {"status": "ok", "db": "ok", "version": app.version}
