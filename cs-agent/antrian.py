"""Antrian pesan di SQLite: simpan dulu, proses satu per satu sesuai urutan masuk."""

import logging

from llm import PESAN_GAGAL, jawab
from toko import Toko

MAKS_PESAN_PER_JAM = 30
HANYA_TEKS = "Maaf, saya baru bisa membaca pesan teks."
log = logging.getLogger("cs-agent")


def simpan(conn, pesan: dict) -> bool:
    """True jika pesan baru diterima. Kiriman ulang dan yang melewati batas diabaikan."""
    with conn:
        jumlah = conn.execute(
            "SELECT COUNT(*) FROM kotak_masuk "
            "WHERE pelanggan = ? AND diterima > datetime('now', '-1 hour')",
            (pesan["pelanggan"],),
        ).fetchone()[0]
        if jumlah >= MAKS_PESAN_PER_JAM:
            return False
        kursor = conn.execute(
            "INSERT OR IGNORE INTO kotak_masuk (id, pelanggan, nomor, teks) "
            "VALUES (:id, :pelanggan, :nomor, :teks)",
            pesan,
        )
    return kursor.rowcount == 1


def tandai_terputus(conn) -> None:
    """Saat start: pesan yang terpotong tidak diulang agar pesanan dan balasan tidak ganda."""
    with conn:
        conn.execute("UPDATE kotak_masuk SET status = 'gagal' WHERE status = 'proses'")


def _status(conn, id_pesan: str, status: str) -> None:
    with conn:
        conn.execute("UPDATE kotak_masuk SET status = ? WHERE id = ?", (status, id_pesan))


def proses_satu(conn, client, kirim) -> bool:
    """Proses pesan tertua yang antri. False jika antrian kosong."""
    baris = conn.execute(
        "SELECT id, pelanggan, nomor, teks FROM kotak_masuk "
        "WHERE status = 'antri' ORDER BY rowid LIMIT 1"
    ).fetchone()
    if not baris:
        return False
    id_pesan, pelanggan, nomor, teks = baris
    _status(conn, id_pesan, "proses")
    status = "selesai"
    try:
        if teks is None:
            balasan = HANYA_TEKS
        else:
            toko = Toko(conn, pelanggan)
            riwayat = toko.ambil_riwayat()
            balasan = jawab(client, toko, riwayat, teks)
            toko.simpan_riwayat(riwayat)
    except Exception:  # batas worker: satu pesan gagal tidak boleh menghentikan antrian
        log.exception("Agent gagal memproses %s", id_pesan)
        balasan, status = PESAN_GAGAL, "gagal"
    try:
        kirim(pelanggan, nomor, balasan)
    except Exception:
        log.exception("Gagal mengirim balasan untuk %s", id_pesan)
        status = "gagal"
    _status(conn, id_pesan, status)
    return True
