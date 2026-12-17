"""API web chat untuk frontend Next.js (folder web/).

Jalankan: python -m uvicorn main:app --env-file .env --port 8001   (satu worker saja)
Semua endpoint di bawah /api; frontend meneruskan /api/* ke sini sehingga cookie satu origin.
"""

import os
import threading
from contextlib import asynccontextmanager

from fastapi import Cookie, FastAPI, HTTPException, Response
from pydantic import BaseModel

import kasir
import web_chat
from db import alamat_db, buka
from llm import buat_client
from toko import Toko

kunci = threading.Lock()  # satu pesan diproses pada satu waktu (jalankan satu worker saja)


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


def pasang_cookie(response: Response, nama: str, nilai: str, umur: int) -> None:
    response.set_cookie(
        nama,
        nilai,
        httponly=True,
        samesite="lax",
        max_age=umur,
        # aktif saat diakses lewat HTTPS
        secure=bool(os.getenv("VERCEL")) or os.getenv("COOKIE_SECURE") == "1",
    )


def pastikan_sesi(sesi: str | None, response: Response) -> str:
    """Pakai sesi dari cookie, atau buat sesi baru dan pasang cookie-nya."""
    if web_chat.sesi_valid(sesi):
        return sesi
    sesi = web_chat.sesi_baru()
    pasang_cookie(response, "sesi", sesi, 86400)
    return sesi


def sesi_wajib(sesi: str | None) -> str:
    if not web_chat.sesi_valid(sesi):
        raise HTTPException(400, "Belum ada pesanan di sesi ini.")
    return sesi


def dengan_db(fungsi):
    """Jalankan fungsi(conn) bergantian dengan permintaan lain; Ditolak menjadi error HTTP."""
    with kunci:
        conn = buka(alamat_db())
        try:
            return fungsi(conn)
        except (web_chat.Ditolak, kasir.Galat) as e:
            raise HTTPException(e.kode, e.pesan) from e
        finally:
            conn.close()


@app.post("/api/chat")
def chat(pesan: Pesan, response: Response, sesi: str | None = Cookie(default=None)):
    sesi = pastikan_sesi(sesi, response)
    return dengan_db(lambda conn: web_chat.balas(conn, app.state.client, sesi, pesan.teks))


@app.get("/api/menu")
def menu():
    return dengan_db(web_chat.menu)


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
def reset(sesi: str | None = Cookie(default=None)):
    """Mulai percakapan baru. Sesi (pesanan, pembayaran, struk, meja) tetap disimpan."""
    if web_chat.sesi_valid(sesi):
        dengan_db(lambda conn: web_chat.reset_percakapan(conn, sesi))
    return {"ok": True}


# ---------- pesanan, pembayaran, struk (pelanggan) ----------


@app.get("/api/pesanan")
def pesanan_saya(sesi: str | None = Cookie(default=None)):
    if not web_chat.sesi_valid(sesi):
        return {"pesanan": [], "tagihan": {"total": 0, "jumlah": 0}, "pembayaran": None,
                "alur": [], "demo": kasir.mode_demo()}
    return dengan_db(lambda conn: kasir.pesanan_saya(conn, sesi))


@app.post("/api/pesanan/{nomor}/batal")
def batalkan(nomor: int, sesi: str | None = Cookie(default=None)):
    sesi = sesi_wajib(sesi)
    return dengan_db(lambda conn: kasir.batalkan_pesanan(conn, sesi, nomor))


class Bayar(BaseModel):
    metode: str


@app.post("/api/bayar")
def bayar(data: Bayar, sesi: str | None = Cookie(default=None)):
    sesi = sesi_wajib(sesi)
    return dengan_db(
        lambda conn: kasir.buat_pembayaran(conn, sesi, data.metode, Toko(conn, sesi).meja())
    )


@app.post("/api/bayar/{kode}/simulasi")
def simulasi_bayar(kode: str, sesi: str | None = Cookie(default=None)):
    sesi = sesi_wajib(sesi)
    return dengan_db(lambda conn: kasir.simulasi_bayar(conn, sesi, kode))


@app.get("/api/struk/{kode}")
def struk(kode: str, sesi: str | None = Cookie(default=None)):
    sesi = sesi_wajib(sesi)
    return dengan_db(lambda conn: kasir.struk(conn, kode, sesi))


# ---------- staf ----------


def staf_wajib(conn, staf: str | None) -> None:
    if not kasir.staf_valid(conn, staf):
        raise kasir.Galat(401, "Silakan masuk sebagai staf.")


class MasukStaf(BaseModel):
    password: str


@app.post("/api/staf/masuk")
def masuk_staf(data: MasukStaf, response: Response):
    token = dengan_db(lambda conn: kasir.masuk_staf(conn, data.password))
    pasang_cookie(response, "staf", token, kasir.UMUR_SESI_STAF)
    return {"ok": True}


@app.post("/api/staf/keluar")
def keluar_staf(response: Response, staf: str | None = Cookie(default=None)):
    dengan_db(lambda conn: kasir.keluar_staf(conn, staf))
    response.delete_cookie("staf")
    return {"ok": True}


def sebagai_staf(staf: str | None, fungsi):
    def jalan(conn):
        staf_wajib(conn, staf)
        return fungsi(conn)

    return dengan_db(jalan)


@app.get("/api/staf/papan")
def papan(staf: str | None = Cookie(default=None)):
    return sebagai_staf(staf, kasir.papan_staf)


class UbahStatus(BaseModel):
    status: str


@app.post("/api/staf/pesanan/{nomor}/status")
def ubah_status(nomor: int, data: UbahStatus, staf: str | None = Cookie(default=None)):
    return sebagai_staf(staf, lambda conn: kasir.ubah_status_staf(conn, nomor, data.status))


@app.post("/api/staf/bayar/{kode}/terima")
def terima_tunai(kode: str, staf: str | None = Cookie(default=None)):
    return sebagai_staf(staf, lambda conn: kasir.terima_tunai(conn, kode))


@app.get("/api/staf/struk/{kode}")
def struk_staf(kode: str, staf: str | None = Cookie(default=None)):
    return sebagai_staf(staf, lambda conn: kasir.struk(conn, kode))


@app.post("/api/staf/eskalasi/{nomor}/tutup")
def tutup_eskalasi(nomor: int, staf: str | None = Cookie(default=None)):
    return sebagai_staf(staf, lambda conn: kasir.tutup_eskalasi(conn, nomor))
