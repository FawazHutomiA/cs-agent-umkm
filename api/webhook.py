"""Server webhook WhatsApp.

Jalankan: python -m uvicorn webhook:app --env-file .env --port 8000   (satu worker saja)
"""

import hmac
import json
import logging
import os
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response

import antrian
import wa
from db import buka
from llm import buat_client

WAJIB = ["GEMINI_API_KEY", "WA_ACCESS_TOKEN", "WA_PHONE_NUMBER_ID", "WA_APP_SECRET", "WA_VERIFY_TOKEN"]
MAKS_BODY = 3 * 1024 * 1024

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("cs-agent")
ada_pesan = threading.Event()
berhenti = threading.Event()


def path_db() -> str:
    return os.getenv("DB_PATH", "toko.db")


def pekerja(client) -> None:
    conn = buka(path_db())
    antrian.tandai_terputus(conn)
    while not berhenti.is_set():
        try:
            if antrian.proses_satu(conn, client, wa.kirim):
                continue
        except Exception:
            log.exception("Worker error")
        ada_pesan.wait(timeout=2)
        ada_pesan.clear()
    conn.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    kurang = [n for n in WAJIB if not os.getenv(n)]
    if kurang:
        raise RuntimeError(f"Variabel belum diisi di .env: {', '.join(kurang)}")
    berhenti.clear()
    thread = threading.Thread(target=pekerja, args=(buat_client(),), daemon=True)
    thread.start()
    yield
    berhenti.set()
    ada_pesan.set()
    thread.join(timeout=5)


app = FastAPI(lifespan=lifespan)


@app.get("/webhook")
def verifikasi(request: Request):
    q = request.query_params
    cocok = hmac.compare_digest(
        q.get("hub.verify_token", "").encode(), os.environ["WA_VERIFY_TOKEN"].encode()
    )
    if q.get("hub.mode") == "subscribe" and cocok:
        return Response(q.get("hub.challenge", ""), media_type="text/plain")
    return Response(status_code=403)


@app.post("/webhook")
async def terima(request: Request):
    body = bytearray()
    async for potongan in request.stream():
        body.extend(potongan)
        if len(body) > MAKS_BODY:
            return Response(status_code=413)
    body = bytes(body)
    tanda = request.headers.get("x-hub-signature-256")
    if not wa.signature_valid(os.environ["WA_APP_SECRET"], body, tanda):
        return Response(status_code=401)
    pesan = wa.baca_pesan(json.loads(body), os.environ["WA_PHONE_NUMBER_ID"])
    if pesan:
        conn = buka(path_db())
        try:
            for p in pesan:
                antrian.simpan(conn, p)
        finally:
            conn.close()
        ada_pesan.set()
    return Response(status_code=200)
