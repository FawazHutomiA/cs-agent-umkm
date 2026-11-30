"""Server web chat. Jalankan: python -m uvicorn web:app --env-file .env --port 8001"""

import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Cookie, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel

import web_chat
from db import buka
from llm import buat_client

HALAMAN = Path(__file__).with_name("web.html")
kunci = threading.Lock()  # satu pesan diproses pada satu waktu (jalankan satu worker saja)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        raise RuntimeError("GEMINI_API_KEY belum diisi di .env")
    app.state.client = buat_client()
    yield


app = FastAPI(lifespan=lifespan)


class Pesan(BaseModel):
    teks: str


@app.get("/")
def halaman():
    return FileResponse(HALAMAN)


@app.post("/chat")
def chat(pesan: Pesan, response: Response, sesi: str | None = Cookie(default=None)):
    if not web_chat.sesi_valid(sesi):
        sesi = web_chat.sesi_baru()
        response.set_cookie(
            "sesi",
            sesi,
            httponly=True,
            samesite="lax",
            max_age=86400,
            secure=os.getenv("COOKIE_SECURE") == "1",  # aktifkan saat diakses lewat HTTPS
        )
    with kunci:
        conn = buka(os.getenv("WEB_DB_PATH", "web.db"))
        try:
            return web_chat.balas(conn, app.state.client, sesi, pesan.teks)
        except web_chat.Ditolak as e:
            raise HTTPException(e.kode, e.pesan) from e
        finally:
            conn.close()


@app.post("/reset")
def reset(response: Response):
    response.delete_cookie("sesi")
    return {"ok": True}
