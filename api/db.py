"""Koneksi dan skema: PostgreSQL Neon (DATABASE_URL) di lokal dan Vercel, SQLite untuk tes.

SQL di proyek ini ditulis dengan placeholder "?". Antrian WhatsApp (antrian.py) hanya SQLite.
"""

import os
import sqlite3
from datetime import datetime, timedelta, timezone

SKEMA = """
CREATE TABLE IF NOT EXISTS produk (
    nama TEXT PRIMARY KEY,
    harga INTEGER NOT NULL,
    stok INTEGER NOT NULL CHECK (stok >= 0),
    kategori TEXT NOT NULL DEFAULT '',
    deskripsi TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS pesanan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pelanggan TEXT NOT NULL,
    nama TEXT NOT NULL,
    jumlah INTEGER NOT NULL,
    total INTEGER NOT NULL,
    dibuat TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'diterima',
    meja INTEGER,
    pembayaran_id INTEGER,
    status_diubah TEXT
);
CREATE TABLE IF NOT EXISTS pembayaran (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kode TEXT NOT NULL UNIQUE,
    pelanggan TEXT NOT NULL,
    metode TEXT NOT NULL,
    total INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'menunggu',
    dibuat TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    lunas_pada TEXT
);
CREATE TABLE IF NOT EXISTS staf_sesi (
    token_hash TEXT PRIMARY KEY,
    dibuat TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS staf_gagal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    waktu TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS eskalasi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pelanggan TEXT NOT NULL,
    alasan TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'terbuka',
    dibuat TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS pelanggan (
    id TEXT PRIMARY KEY,
    giliran INTEGER NOT NULL DEFAULT 0,
    pesan_terakhir TEXT NOT NULL DEFAULT '',
    draf TEXT,
    riwayat TEXT NOT NULL DEFAULT '[]',
    meja INTEGER
);
CREATE TABLE IF NOT EXISTS kotak_masuk (
    id TEXT PRIMARY KEY,
    pelanggan TEXT NOT NULL,
    nomor TEXT,
    teks TEXT,
    status TEXT NOT NULL DEFAULT 'antri',
    diterima TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

# (nama, harga, stok awal, kategori, deskripsi). Nama huruf kecil dipakai tools sebagai kunci.
PRODUK_AWAL = [
    ("espresso", 13000, 15, "kopi", "Satu shot kopi pekat dari biji arabika Gayo."),
    ("americano", 15000, 8, "kopi", "Espresso dengan air panas. Ringan, tanpa susu."),
    ("kopi susu", 18000, 12, "kopi", "Espresso, susu segar, dan sedikit gula. Favorit pelanggan."),
    ("es kopi gula aren", 20000, 14, "kopi", "Kopi susu dingin dengan manis gula aren asli."),
    ("cappuccino", 22000, 10, "kopi", "Espresso dengan susu panas dan busa tebal."),
    ("caffe latte", 22000, 10, "kopi", "Espresso dengan banyak susu panas, lembut dan creamy."),
    ("v60", 25000, 6, "kopi", "Kopi seduh manual, rasa buah dan bersih. Disajikan tanpa susu."),
    ("matcha latte", 24000, 9, "non-kopi", "Matcha Jepang dengan susu segar, panas atau dingin."),
    ("cokelat panas", 20000, 11, "non-kopi", "Cokelat hitam leleh dengan susu panas."),
    ("teh tarik", 15000, 12, "non-kopi", "Teh hitam dan susu kental manis yang ditarik hingga berbusa."),
    ("croissant", 18000, 7, "makanan", "Croissant mentega, renyah di luar dan lembut di dalam."),
    ("roti bakar", 15000, 0, "makanan", "Roti bakar cokelat keju."),
    ("pisang goreng", 12000, 10, "makanan", "Pisang kepok goreng tepung dengan taburan gula halus."),
    ("kentang goreng", 17000, 9, "makanan", "Kentang goreng renyah dengan saus sambal dan mayones."),
]
# Produk baru ditambahkan; produk lama hanya dilengkapi kategori dan deskripsinya.
# Harga dan stok yang sudah ada di database tidak ditimpa.
ISI_PRODUK = (
    "INSERT INTO produk (nama, harga, stok, kategori, deskripsi) VALUES (?, ?, ?, ?, ?) "
    "ON CONFLICT (nama) DO UPDATE SET kategori = excluded.kategori, deskripsi = excluded.deskripsi "
    "WHERE produk.deskripsi = ''"
)
_sudah_disiapkan: set[str] = set()
# Kolom yang ditambahkan setelah tabel pertama kali dibuat: (tabel, kolom, definisi).
KOLOM_BARU = [
    ("produk", "kategori", "TEXT NOT NULL DEFAULT ''"),
    ("produk", "deskripsi", "TEXT NOT NULL DEFAULT ''"),
    ("pesanan", "status", "TEXT NOT NULL DEFAULT 'diterima'"),
    ("pesanan", "meja", "INTEGER"),
    ("pelanggan", "meja", "INTEGER"),
    ("pesanan", "pembayaran_id", "INTEGER"),
    ("pesanan", "status_diubah", "TEXT"),
]


def skema_postgres() -> str:
    tambahan = "".join(
        f"ALTER TABLE {t} ADD COLUMN IF NOT EXISTS {k} {d};\n" for t, k, d in KOLOM_BARU
    )
    return (SKEMA + tambahan).replace(
        "INTEGER PRIMARY KEY AUTOINCREMENT", "INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY"
    ).replace(
        "DEFAULT CURRENT_TIMESTAMP",
        "DEFAULT to_char(now() AT TIME ZONE 'utc', 'YYYY-MM-DD HH24:MI:SS')",
    )


class Postgres:
    """Membuat koneksi psycopg (autocommit) dipakai seperti koneksi sqlite3 di proyek ini."""

    def __init__(self, mentah):
        self.mentah = mentah
        self._transaksi = []

    def execute(self, sql: str, params=()):
        return self.mentah.execute(sql.replace("?", "%s"), tuple(params) or None)

    def executemany(self, sql: str, baris) -> None:
        with self.mentah.cursor() as kursor:
            kursor.executemany(sql.replace("?", "%s"), baris)

    def __enter__(self):
        transaksi = self.mentah.transaction()
        transaksi.__enter__()
        self._transaksi.append(transaksi)
        return self

    def __exit__(self, *galat):
        return self._transaksi.pop().__exit__(*galat)

    def close(self) -> None:
        self.mentah.close()


def siapkan_postgres(conn: Postgres) -> None:
    with conn:
        conn.execute("SELECT pg_advisory_xact_lock(74120)")  # cegah dua instance membuat tabel
        conn.execute(skema_postgres())
        conn.executemany(ISI_PRODUK, PRODUK_AWAL)


def waktu(detik_lalu: float = 0) -> str:
    """Waktu UTC (dikurangi `detik_lalu`), formatnya sama dengan kolom DEFAULT CURRENT_TIMESTAMP."""
    return (datetime.now(timezone.utc) - timedelta(seconds=detik_lalu)).strftime("%Y-%m-%d %H:%M:%S")


def alamat_db() -> str:
    """DATABASE_URL (PostgreSQL Neon), di Vercel maupun di komputer lokal lewat api/.env.

    Jika kosong, file SQLite di WEB_DB_PATH (bawaan web.db); dipakai tes dengan DATABASE_URL="".
    """
    return os.getenv("DATABASE_URL") or os.getenv("WEB_DB_PATH", "web.db")


def buka(path: str = ":memory:"):
    """Buka koneksi, buat tabel, isi produk contoh jika belum ada. Satu koneksi per thread."""
    if path.startswith(("postgres://", "postgresql://")):
        import psycopg  # hanya dibutuhkan untuk PostgreSQL

        # prepare_threshold=None: aman untuk connection pooler (PgBouncer)
        conn = Postgres(psycopg.connect(path, autocommit=True, prepare_threshold=None))
        if path not in _sudah_disiapkan:
            siapkan_postgres(conn)
            _sudah_disiapkan.add(path)
        return conn

    conn = sqlite3.connect(path, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SKEMA)
    # Database lama ditambah kolom yang belum ada.
    for tabel, kolom, definisi in KOLOM_BARU:
        if kolom not in [k[1] for k in conn.execute(f"PRAGMA table_info({tabel})")]:
            with conn:
                conn.execute(f"ALTER TABLE {tabel} ADD COLUMN {kolom} {definisi}")
    with conn:
        conn.executemany(ISI_PRODUK, PRODUK_AWAL)
    return conn
