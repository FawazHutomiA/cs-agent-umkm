"""Pembayaran, status pesanan, struk, dan sesi staf. Tidak bergantung pada LLM.

Pembayaran di proyek ini simulasi: tidak ada uang sungguhan dan tidak ada gateway. QRIS dianggap
lunas lewat tombol simulasi (pengganti notifikasi gateway); tunai dianggap lunas saat staf menerima
uangnya di kasir. Agent tidak punya tool untuk mengubah status pembayaran.
"""

import hashlib
import hmac
import os
import secrets

from db import waktu
from toko import ALUR_STATUS, MENUNGGU_BAYAR, STATUS_AKTIF

METODE = ("qris", "tunai")
NAMA_TOKO = "Kopi Kita"
ALAMAT_TOKO = "Jalan Contoh No. 1 (alamat dummy)"
# Mode demo: status maju sendiri setelah dibayar (detik sejak perubahan status terakhir).
JEDA_DEMO = {"dibayar": 10, "diterima": 10, "diproses": 40, "siap": 40}
# Perubahan status yang boleh dilakukan staf.
LANJUT = {"dibayar": "diproses", "diterima": "diproses", "diproses": "siap", "siap": "selesai"}
UMUR_SESI_STAF = 12 * 3600
MAKS_GAGAL_LOGIN = 10  # per 15 menit, semua percobaan digabung


class Galat(Exception):
    """Ditolak karena aturan toko. `kode` adalah kode status HTTP yang sesuai."""

    def __init__(self, kode: int, pesan: str):
        super().__init__(pesan)
        self.kode, self.pesan = kode, pesan


def mode_demo() -> bool:
    return os.getenv("DEMO_OTOMATIS", "1") != "0"


def _ord(i: int) -> str:
    return f"ORD-{i:03d}"


# ---------- pelanggan ----------


def majukan_otomatis(conn) -> None:
    """Mode demo: majukan status yang sudah lewat jedanya. Dipanggil setiap kali status dibaca."""
    if not mode_demo():
        return
    with conn:
        for status, jeda in JEDA_DEMO.items():
            conn.execute(
                "UPDATE pesanan SET status = ?, status_diubah = ? "
                "WHERE status = ? AND pembayaran_id IS NOT NULL AND status_diubah <= ?",
                (LANJUT[status], waktu(), status, waktu(jeda)),
            )


def _isi_qr(kode: str, total: int) -> str:
    """Isi QR simulasi, bukan QRIS sungguhan (tidak bisa dibayar dengan aplikasi bank)."""
    return f"KOPIKITA-SIMULASI|{kode}|{total}"


def _pembayaran_menunggu(conn, pelanggan: str):
    return conn.execute(
        "SELECT id, kode, metode, total FROM pembayaran "
        "WHERE pelanggan = ? AND status = 'menunggu' ORDER BY id DESC LIMIT 1",
        (pelanggan,),
    ).fetchone()


def pesanan_saya(conn, pelanggan: str) -> dict:
    """Pesanan pelanggan ini (terbaru dulu), tagihan yang belum dibayar, dan pembayaran yang menunggu."""
    majukan_otomatis(conn)
    baris = conn.execute(
        "SELECT p.id, p.nama, p.jumlah, p.total, p.status, p.meja, p.dibuat, b.kode, b.status "
        "FROM pesanan p LEFT JOIN pembayaran b ON b.id = p.pembayaran_id "
        "WHERE p.pelanggan = ? ORDER BY p.id DESC LIMIT 30",
        (pelanggan,),
    )
    pesanan = [
        {
            "id": _ord(i),
            "nama": n,
            "jumlah": j,
            "total": t,
            "status": s,
            "meja": m,
            "dibuat": d,
            "kode_bayar": kb if sb == "lunas" else None,
        }
        for i, n, j, t, s, m, d, kb, sb in baris
    ]
    belum = [p for p in pesanan if p["status"] == MENUNGGU_BAYAR]
    menunggu = _pembayaran_menunggu(conn, pelanggan)
    return {
        "pesanan": pesanan,
        "tagihan": {"total": sum(p["total"] for p in belum), "jumlah": len(belum)},
        "pembayaran": (
            {"kode": menunggu[1], "metode": menunggu[2], "total": menunggu[3], "status": "menunggu",
             "qr": _isi_qr(menunggu[1], menunggu[3]) if menunggu[2] == "qris" else None}
            if menunggu
            else None
        ),
        "alur": list(ALUR_STATUS),
        "demo": mode_demo(),
    }


def buat_pembayaran(conn, pelanggan: str, metode: str, meja: int | None) -> dict:
    """Satukan semua pesanan yang belum dibayar menjadi satu pembayaran.

    Pembayaran lama yang masih menunggu dibatalkan, sehingga pelanggan bisa ganti metode
    atau menambah pesanan lalu membayar semuanya sekaligus.
    """
    if metode not in METODE:
        raise Galat(400, "Metode pembayaran harus qris atau tunai.")
    if meja is None:
        raise Galat(400, "Pilih nomor meja dulu agar pesanan bisa diantar.")
    with conn:
        conn.execute(
            "UPDATE pembayaran SET status = 'batal' WHERE pelanggan = ? AND status = 'menunggu'",
            (pelanggan,),
        )
        belum = conn.execute(
            "SELECT id, total FROM pesanan WHERE pelanggan = ? AND status = ?",
            (pelanggan, MENUNGGU_BAYAR),
        ).fetchall()
        if not belum:
            raise Galat(400, "Tidak ada pesanan yang perlu dibayar.")
        total = sum(t for _, t in belum)
        kode = "PAY-" + secrets.token_hex(3).upper()
        nomor = conn.execute(
            "INSERT INTO pembayaran (kode, pelanggan, metode, total) VALUES (?, ?, ?, ?) RETURNING id",
            (kode, pelanggan, metode, total),
        ).fetchall()[0][0]
        for i, _ in belum:
            conn.execute("UPDATE pesanan SET pembayaran_id = ? WHERE id = ?", (nomor, i))
    return {
        "kode": kode,
        "metode": metode,
        "total": total,
        "status": "menunggu",
        "qr": _isi_qr(kode, total) if metode == "qris" else None,
    }


def _lunasi(conn, syarat: str, nilai: tuple) -> dict:
    """Tandai pembayaran lunas dan pesanannya 'dibayar'. `syarat` hanya dari kode, bukan input."""
    with conn:
        b = conn.execute(
            f"SELECT id, kode, status, total FROM pembayaran WHERE {syarat}", nilai
        ).fetchone()
        if not b:
            raise Galat(404, "Pembayaran tidak ditemukan.")
        if b[2] != "menunggu":
            raise Galat(409, "Pembayaran ini sudah lunas." if b[2] == "lunas" else "Pembayaran ini sudah dibatalkan.")
        sekarang = waktu()
        conn.execute(
            "UPDATE pembayaran SET status = 'lunas', lunas_pada = ? WHERE id = ? AND status = 'menunggu'",
            (sekarang, b[0]),
        )
        conn.execute(
            "UPDATE pesanan SET status = 'dibayar', status_diubah = ? WHERE pembayaran_id = ? AND status = ?",
            (sekarang, b[0], MENUNGGU_BAYAR),
        )
    return {"kode": b[1], "status": "lunas", "total": b[3]}


def simulasi_bayar(conn, pelanggan: str, kode: str) -> dict:
    """Pengganti notifikasi gateway QRIS. Tunai hanya bisa disimulasikan di mode demo."""
    b = conn.execute(
        "SELECT metode FROM pembayaran WHERE kode = ? AND pelanggan = ?", (kode, pelanggan)
    ).fetchone()
    if not b:
        raise Galat(404, "Pembayaran tidak ditemukan.")
    if b[0] == "tunai" and not mode_demo():
        raise Galat(403, "Pembayaran tunai dikonfirmasi kasir.")
    return _lunasi(conn, "kode = ? AND pelanggan = ?", (kode, pelanggan))


def batalkan_pesanan(conn, pelanggan: str, nomor: int) -> dict:
    """Pelanggan hanya boleh membatalkan pesanannya sendiri yang belum dibayar. Stok dikembalikan."""
    with conn:
        p = conn.execute(
            "SELECT nama, jumlah, pembayaran_id FROM pesanan WHERE id = ? AND pelanggan = ? AND status = ?",
            (nomor, pelanggan, MENUNGGU_BAYAR),
        ).fetchone()
        if not p:
            raise Galat(409, "Pesanan ini tidak bisa dibatalkan (sudah dibayar atau bukan milik Anda).")
        _batal(conn, nomor, p[0], p[1], p[2])
    return {"id": _ord(nomor), "status": "dibatalkan"}


def _batal(conn, nomor: int, nama: str, jumlah: int, pembayaran_id) -> None:
    """Dipanggil di dalam transaksi. Pembayaran yang menunggu ikut dibatalkan agar totalnya tidak basi."""
    conn.execute(
        "UPDATE pesanan SET status = 'dibatalkan', status_diubah = ?, pembayaran_id = NULL WHERE id = ?",
        (waktu(), nomor),
    )
    conn.execute("UPDATE produk SET stok = stok + ? WHERE nama = ?", (jumlah, nama))
    if pembayaran_id:
        conn.execute(
            "UPDATE pembayaran SET status = 'batal' WHERE id = ? AND status = 'menunggu'", (pembayaran_id,)
        )
        conn.execute(
            "UPDATE pesanan SET pembayaran_id = NULL WHERE pembayaran_id = ? AND status = ?",
            (pembayaran_id, MENUNGGU_BAYAR),
        )


def struk(conn, kode: str, pelanggan: str | None = None) -> dict:
    """Struk pembayaran yang sudah lunas. `pelanggan=None` hanya untuk staf."""
    syarat, nilai = ("kode = ?", (kode,)) if pelanggan is None else ("kode = ? AND pelanggan = ?", (kode, pelanggan))
    b = conn.execute(
        f"SELECT id, kode, metode, total, status, lunas_pada FROM pembayaran WHERE {syarat}", nilai
    ).fetchone()
    if not b or b[4] != "lunas":
        raise Galat(404, "Struk belum tersedia. Struk terbit setelah pembayaran lunas.")
    item = conn.execute(
        "SELECT id, nama, jumlah, total, meja FROM pesanan WHERE pembayaran_id = ? ORDER BY id", (b[0],)
    ).fetchall()
    return {
        "toko": NAMA_TOKO,
        "alamat": ALAMAT_TOKO,
        "kode": b[1],
        "metode": b[2],
        "total": b[3],
        "lunas_pada": b[5],  # UTC
        "meja": next((m for *_, m in item if m), None),
        "item": [
            {"id": _ord(i), "nama": n, "jumlah": j, "harga": t // j, "total": t}
            for i, n, j, t, _ in item
        ],
    }


# ---------- staf ----------


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def masuk_staf(conn, password: str) -> str:
    """Kembalikan token sesi baru jika password cocok dengan STAFF_PASSWORD."""
    benar = os.getenv("STAFF_PASSWORD", "")
    if not benar:
        raise Galat(503, "Login staf belum diaktifkan (STAFF_PASSWORD belum diisi).")
    gagal = conn.execute("SELECT COUNT(*) FROM staf_gagal WHERE waktu > ?", (waktu(900),)).fetchone()[0]
    if gagal >= MAKS_GAGAL_LOGIN:
        raise Galat(429, "Terlalu banyak percobaan. Coba lagi 15 menit lagi.")
    if not hmac.compare_digest(password.encode(), benar.encode()):
        with conn:
            conn.execute("INSERT INTO staf_gagal (waktu) VALUES (?)", (waktu(),))
        raise Galat(401, "Password salah.")
    token = secrets.token_urlsafe(32)
    with conn:
        conn.execute("DELETE FROM staf_sesi WHERE dibuat < ?", (waktu(UMUR_SESI_STAF),))
        conn.execute("INSERT INTO staf_sesi (token_hash, dibuat) VALUES (?, ?)", (_hash(token), waktu()))
    return token


def staf_valid(conn, token: str | None) -> bool:
    if not token or not os.getenv("STAFF_PASSWORD"):
        return False
    ada = conn.execute(
        "SELECT 1 FROM staf_sesi WHERE token_hash = ? AND dibuat > ?", (_hash(token), waktu(UMUR_SESI_STAF))
    ).fetchone()
    return bool(ada)


def keluar_staf(conn, token: str | None) -> None:
    if token:
        with conn:
            conn.execute("DELETE FROM staf_sesi WHERE token_hash = ?", (_hash(token),))


def papan_staf(conn) -> dict:
    """Pesanan aktif, tunai yang menunggu di kasir, dan eskalasi terbuka."""
    majukan_otomatis(conn)
    tanda = ", ".join("?" * len(STATUS_AKTIF))
    pesanan = conn.execute(
        "SELECT p.id, p.nama, p.jumlah, p.total, p.status, p.meja, p.dibuat, b.kode, b.metode "
        f"FROM pesanan p LEFT JOIN pembayaran b ON b.id = p.pembayaran_id WHERE p.status IN ({tanda}) "
        "ORDER BY p.id",
        STATUS_AKTIF,
    ).fetchall()
    tunai = conn.execute(
        "SELECT b.kode, b.total, b.dibuat, (SELECT MAX(meja) FROM pesanan WHERE pembayaran_id = b.id) "
        "FROM pembayaran b WHERE b.status = 'menunggu' AND b.metode = 'tunai' ORDER BY b.id"
    ).fetchall()
    selesai = conn.execute(
        "SELECT b.kode, b.total, b.metode, b.lunas_pada FROM pembayaran b WHERE b.status = 'lunas' "
        "ORDER BY b.id DESC LIMIT 10"
    ).fetchall()
    eskalasi = conn.execute(
        "SELECT id, alasan, dibuat FROM eskalasi WHERE status = 'terbuka' ORDER BY id"
    ).fetchall()
    return {
        "pesanan": [
            {"id": _ord(i), "nomor": i, "nama": n, "jumlah": j, "total": t, "status": s, "meja": m,
             "dibuat": d, "kode_bayar": k, "metode": mt}
            for i, n, j, t, s, m, d, k, mt in pesanan
        ],
        "tunai_menunggu": [{"kode": k, "total": t, "dibuat": d, "meja": m} for k, t, d, m in tunai],
        "lunas_terakhir": [{"kode": k, "total": t, "metode": mt, "lunas_pada": w} for k, t, mt, w in selesai],
        "eskalasi": [{"nomor": i, "alasan": a, "dibuat": d} for i, a, d in eskalasi],
        "demo": mode_demo(),
    }


def terima_tunai(conn, kode: str) -> dict:
    b = conn.execute("SELECT metode FROM pembayaran WHERE kode = ?", (kode,)).fetchone()
    if not b:
        raise Galat(404, "Pembayaran tidak ditemukan.")
    if b[0] != "tunai":
        raise Galat(400, "Pembayaran ini bukan tunai.")
    return _lunasi(conn, "kode = ?", (kode,))


def ubah_status_staf(conn, nomor: int, status: str) -> dict:
    """Staf memajukan status satu langkah, atau membatalkan pesanan yang belum selesai."""
    with conn:
        p = conn.execute(
            "SELECT status, nama, jumlah, pembayaran_id FROM pesanan WHERE id = ?", (nomor,)
        ).fetchone()
        if not p:
            raise Galat(404, "Pesanan tidak ditemukan.")
        sekarang = p[0]
        if status == "dibatalkan":
            if sekarang not in STATUS_AKTIF:
                raise Galat(409, f"Pesanan berstatus {sekarang} tidak bisa dibatalkan.")
            if sekarang == MENUNGGU_BAYAR:
                _batal(conn, nomor, p[1], p[2], p[3])
            else:  # sudah dibayar: pengembalian uang diurus manual, stok tidak dikembalikan
                conn.execute(
                    "UPDATE pesanan SET status = 'dibatalkan', status_diubah = ? WHERE id = ?", (waktu(), nomor)
                )
            return {"id": _ord(nomor), "status": "dibatalkan"}
        if LANJUT.get(sekarang) != status:
            raise Galat(409, f"Status {sekarang} tidak bisa diubah menjadi {status}.")
        conn.execute(
            "UPDATE pesanan SET status = ?, status_diubah = ? WHERE id = ? AND status = ?",
            (status, waktu(), nomor, sekarang),
        )
    return {"id": _ord(nomor), "status": status}


def tutup_eskalasi(conn, nomor: int) -> dict:
    with conn:
        k = conn.execute(
            "UPDATE eskalasi SET status = 'selesai' WHERE id = ? AND status = 'terbuka'", (nomor,)
        )
    if k.rowcount != 1:
        raise Galat(404, "Eskalasi tidak ditemukan atau sudah ditutup.")
    return {"nomor": nomor, "status": "selesai"}
