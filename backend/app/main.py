"""FastAPI uygulama giriş noktası — API + Statik Frontend sunumu."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router as v1_router
from app.core.config import BASE_DIR
from app.db.database import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="HavzaPlan · Bölgesel Tarımsal Üretim Planlama API",
    description="Veri odaklı bölgesel kota yönetimi, havza su bütçesi, kârlılık / fiyat şoku analizi ve kriz kontrol API'si.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(v1_router)


@app.get("/api/health", tags=["Sistem"])
def health():
    return {"status": "ok", "service": "havzaplan-fastapi"}


assets_dir = BASE_DIR / "assets"
if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")


@app.get("/", include_in_schema=False)
def serve_index():
    return FileResponse(str(BASE_DIR / "index.html"))
