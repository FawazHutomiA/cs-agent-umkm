"""Logika web chat: sesi, batas pemakaian, dan panggilan agent. Tidak bergantung pada FastAPI."""

import logging
import re
import secrets
from datetime import datetime, timedelta, timezone

from llm import PESAN_GAGAL, jawab
from toko import JUMLAH_MEJA, Toko

MAKS_PANJANG = 500
MAKS_PER_SESI_PER_JAM = 20
MAKS_PER_HARI = 200  # total semua pengunjung, pelindung kuota
log = logging.getLogger("cs-agent")


class Ditolak(Exception):
    def __init__(self, kode: int, pesan: str):
        super().__init__(pesan)
        self.kode, self.pesan = kode, pesan


def sesi_baru() -> str:
    return "web:" + secrets.token_urlsafe(24)


def sesi_valid(sesi: str | None) -> bool:
    return bool(sesi) and re.fullmatch(r"web:[A-Za-z0-9_-]{32}", sesi) is not None


def _sejak(**selisih) -> str:
    """Waktu UTC di masa lalu, formatnya sama dengan kolom `diterima`."""
    return (datetime.now(timezone.utc) - timedelta(**selisih)).strftime("%Y-%m-%d %H:%M:%S")


def _catat_pemakaian(conn, sesi: str, teks: str) -> None:
    hitung = "SELECT COUNT(*) FROM kotak_masuk WHERE diterima > ?"
    if conn.execute(hitung, (_sejak(days=1),)).fetchone()[0] >= MAKS_PER_HARI:
        raise Ditolak(429, "Kuota demo hari ini sudah habis. Coba lagi besok.")
    per_sesi = conn.execute(
        hitung + " AND pelanggan = ?", (_sejak(hours=1), sesi)
    ).fetchone()[0]
    if per_sesi >= MAKS_PER_SESI_PER_JAM:
        raise Ditolak(429, "Terlalu banyak pesan. Coba lagi nanti.")
    with conn:
        conn.execute(
            "INSERT INTO kotak_masuk (id, pelanggan, teks, status) VALUES (?, ?, ?, 'web')",
            (secrets.token_hex(16), sesi, teks),
        )


def balas(conn, client, sesi: str, teks: str) -> dict:
    """Pemanggil wajib menjalankan fungsi ini bergantian (lihat kunci di main.py)."""
    teks = teks.strip()
    if not teks or len(teks) > MAKS_PANJANG:
        raise Ditolak(400, f"Pesan harus 1 sampai {MAKS_PANJANG} karakter.")
    _catat_pemakaian(conn, sesi, teks)
    toko, jejak = Toko(conn, sesi), []
    riwayat = toko.ambil_riwayat()
    try:
        balasan = jawab(client, toko, riwayat, teks, jejak)
        toko.simpan_riwayat(riwayat)
    except Exception:  # detail error hanya di log, tidak dikirim ke pengunjung
        log.exception("Agent gagal pada web chat")
        balasan = PESAN_GAGAL
    return {"balasan": balasan, "jejak": jejak}


def info_meja(conn, sesi: str | None) -> dict:
    """Meja yang sedang dipilih sesi ini (None jika belum) dan jumlah meja di toko."""
    meja = Toko(conn, sesi).meja() if sesi else None
    return {"meja": meja, "jumlah_meja": JUMLAH_MEJA}


def pilih_meja(conn, sesi: str, nomor: int) -> dict:
    """Dipilih langsung dari tombol di layar, tanpa lewat agent (tidak memakai kuota LLM)."""
    hasil = Toko(conn, sesi).pilih_meja(nomor)
    if "error" in hasil:
        raise Ditolak(400, hasil["error"])
    return {"meja": hasil["meja"], "pesanan_aktif_dipindah": hasil["pesanan_aktif_dipindah"]}


def menu(conn) -> dict:
    """Seluruh menu untuk tampilan bergambar. Tidak butuh sesi dan tidak memakai LLM."""
    baris = conn.execute(
        "SELECT nama, harga, stok, kategori, deskripsi FROM produk ORDER BY "
        "CASE kategori WHEN 'kopi' THEN 0 WHEN 'non-kopi' THEN 1 ELSE 2 END, harga, nama"
    )
    kolom = ("nama", "harga", "stok", "kategori", "deskripsi")
    return {"produk": [dict(zip(kolom, b)) for b in baris]}


def reset_percakapan(conn, sesi: str) -> None:
    """Kosongkan riwayat chat dan draf pesanan; pesanan dan meja tidak tersentuh."""
    with conn:
        conn.execute("UPDATE pelanggan SET riwayat = '[]', draf = NULL WHERE id = ?", (sesi,))
