"""API web chat untuk frontend Next.js (folder web/).

Jalankan: python -m uvicorn main:app --env-file .env --port 8001   (satu worker saja)
Semua endpoint di bawah /api; frontend meneruskan /api/* ke sini sehingga cookie satu origin.
"""

import os
import threading
from contextlib import asynccontextmanager

from fastapi import Cookie, FastAPI, HTTPException, Response
from pydantic import BaseModel

import web_chat
from db import buka
from llm import buat_client

kunci = threading.Lock()  # satu pesan diproses pada satu waktu (jalankan satu worker saja)


def alamat_db() -> str:
    """CS_DATABASE_URL, atau DATABASE_URL khusus di Vercel, selain itu file SQLite.

    DATABASE_URL di komputer lokal diabaikan agar database proyek lain tidak terpakai.
    """
    url = os.getenv("CS_DATABASE_URL")
    if not url and os.getenv("VERCEL"):
        url = os.getenv("DATABASE_URL")
    return url or os.getenv("WEB_DB_PATH", "web.db")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        raise RuntimeError("GEMINI_API_KEY belum diisi")
    if os.getenv("VERCEL") and not alamat_db().startswith("postgres"):
        raise RuntimeError("Di Vercel, DATABASE_URL (PostgreSQL) wajib diisi")
    app.state.client = buat_client()
    yield


app = FastAPI(lifespan=lifespan)


class Pesan(BaseModel):
    teks: str


@app.get("/api/health")
def health():
    return {"ok": True}


def pastikan_sesi(sesi: str | None, response: Response) -> str:
    """Pakai sesi dari cookie, atau buat sesi baru dan pasang cookie-nya."""
    if web_chat.sesi_valid(sesi):
        return sesi
    sesi = web_chat.sesi_baru()
    response.set_cookie(
        "sesi",
        sesi,
        httponly=True,
        samesite="lax",
        max_age=86400,
        # aktif saat diakses lewat HTTPS
        secure=bool(os.getenv("VERCEL")) or os.getenv("COOKIE_SECURE") == "1",
    )
    return sesi


def dengan_db(fungsi):
    """Jalankan fungsi(conn) bergantian dengan permintaan lain; Ditolak menjadi error HTTP."""
    with kunci:
        conn = buka(alamat_db())
        try:
            return fungsi(conn)
        except web_chat.Ditolak as e:
            raise HTTPException(e.kode, e.pesan) from e
        finally:
            conn.close()


@app.post("/api/chat")
def chat(pesan: Pesan, response: Response, sesi: str | None = Cookie(default=None)):
    sesi = pastikan_sesi(sesi, response)
    return dengan_db(lambda conn: web_chat.balas(conn, app.state.client, sesi, pesan.teks))


class PilihMeja(BaseModel):
    nomor: int


@app.get("/api/meja")
def meja(sesi: str | None = Cookie(default=None)):
    sesi = sesi if web_chat.sesi_valid(sesi) else None
    return dengan_db(lambda conn: web_chat.info_meja(conn, sesi))


@app.post("/api/meja")
def pilih_meja(data: PilihMeja, response: Response, sesi: str | None = Cookie(default=None)):
    sesi = pastikan_sesi(sesi, response)
    return dengan_db(lambda conn: web_chat.pilih_meja(conn, sesi, data.nomor))


@app.post("/api/reset")
def reset(response: Response):
    response.delete_cookie("sesi")
    return {"ok": True}
