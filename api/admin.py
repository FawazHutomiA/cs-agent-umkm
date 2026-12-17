"""Alat admin di terminal.

python admin.py web.db                      daftar eskalasi terbuka dan pesanan terakhir
python admin.py web.db tutup 1              tutup eskalasi nomor 1
python admin.py web.db status 1 siap        ubah status pesanan ORD-001

Ganti web.db dengan "postgres" untuk memakai database di variabel CS_DATABASE_URL.
"""

import os
import sys

from db import buka

STATUS_PESANAN = ("diterima", "diproses", "siap", "selesai", "dibatalkan")


def tutup_eskalasi(conn, nomor: int) -> bool:
    with conn:
        k = conn.execute(
            "UPDATE eskalasi SET status = 'selesai' WHERE id = ? AND status = 'terbuka'", (nomor,)
        )
    return k.rowcount == 1


def ubah_status(conn, nomor: int, status: str) -> bool:
    """Hanya mengubah label status. Stok tidak dikembalikan saat dibatalkan."""
    if status not in STATUS_PESANAN:
        return False
    with conn:
        k = conn.execute("UPDATE pesanan SET status = ? WHERE id = ?", (status, nomor))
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


def main(argumen: list[str]) -> None:
    if argumen[:1] == ["postgres"]:
        alamat = os.getenv("CS_DATABASE_URL") or sys.exit("CS_DATABASE_URL belum diset")
    elif argumen and os.path.isfile(argumen[0]):
        alamat = argumen[0]
    else:
        sys.exit("Sebutkan file database yang sudah ada, misalnya: python admin.py web.db")
    conn, sisa = buka(alamat), argumen[1:]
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
