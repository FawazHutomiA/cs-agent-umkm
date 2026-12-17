"""Alat admin di terminal.

python admin.py                   daftar eskalasi terbuka dan pesanan terakhir
python admin.py tutup 1           tutup eskalasi nomor 1
python admin.py status 1 siap     ubah status pesanan ORD-001

Database mengikuti DATABASE_URL (dari api/.env atau terminal), atau WEB_DB_PATH/web.db.
"""

import sys
from pathlib import Path

from db import alamat_db, buka, waktu
from toko import ALUR_STATUS

STATUS_PESANAN = (*ALUR_STATUS, "dibatalkan", "diterima")


def tutup_eskalasi(conn, nomor: int) -> bool:
    with conn:
        k = conn.execute(
            "UPDATE eskalasi SET status = 'selesai' WHERE id = ? AND status = 'terbuka'", (nomor,)
        )
    return k.rowcount == 1


def ubah_status(conn, nomor: int, status: str) -> bool:
    """Mengubah status apa saja tanpa aturan alur (alat darurat). Stok tidak dikembalikan.

    Untuk pekerjaan sehari-hari pakai halaman /staf, yang mengikuti alur dan mengurus stok.
    """
    if status not in STATUS_PESANAN:
        return False
    with conn:
        k = conn.execute(
            "UPDATE pesanan SET status = ?, status_diubah = ? WHERE id = ?", (status, waktu(), nomor)
        )
    return k.rowcount == 1


def ringkasan(conn) -> str:
    baris = ["Eskalasi terbuka:"]
    for n, alasan, dibuat in conn.execute(
        "SELECT id, alasan, dibuat FROM eskalasi WHERE status = 'terbuka' ORDER BY id"
    ):
        baris.append(f"  #{n} [{dibuat} UTC] {alasan!r}")
    baris.append("Pesanan terakhir:")
    for n, nama, jumlah, total, status, meja in conn.execute(
        "SELECT id, nama, jumlah, total, status, meja FROM pesanan ORDER BY id DESC LIMIT 20"
    ):
        tempat = f"meja {meja}" if meja else "meja belum dipilih"
        baris.append(f"  ORD-{n:03d} {jumlah} x {nama} Rp{total} ({status}, {tempat})")
    return "\n".join(baris)


def main(sisa: list[str]) -> None:
    from dotenv import load_dotenv  # di sini, bukan saat import, agar tes tidak ikut membaca .env

    # Baca api/.env (DATABASE_URL produksi). Variabel yang sudah diset di terminal tetap menang.
    load_dotenv(Path(__file__).with_name(".env"))
    conn = buka(alamat_db())
    if not sisa:
        print(ringkasan(conn))
    elif len(sisa) == 2 and sisa[0] == "tutup" and sisa[1].isdigit():
        print("Ditutup." if tutup_eskalasi(conn, int(sisa[1])) else "Eskalasi tidak ditemukan.")
    elif len(sisa) == 3 and sisa[0] == "status" and sisa[1].isdigit():
        berhasil = ubah_status(conn, int(sisa[1]), sisa[2])
        print("Diubah." if berhasil else f"Gagal. Pilihan status: {', '.join(STATUS_PESANAN)}")
    else:
        print(__doc__)
    conn.close()


if __name__ == "__main__":
    main(sys.argv[1:])
