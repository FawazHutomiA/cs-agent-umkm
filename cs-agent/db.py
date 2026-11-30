"""Koneksi dan skema SQLite."""

import sqlite3

SKEMA = """
CREATE TABLE IF NOT EXISTS produk (
    nama TEXT PRIMARY KEY,
    harga INTEGER NOT NULL,
    stok INTEGER NOT NULL CHECK (stok >= 0)
);
CREATE TABLE IF NOT EXISTS pesanan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pelanggan TEXT NOT NULL,
    nama TEXT NOT NULL,
    jumlah INTEGER NOT NULL,
    total INTEGER NOT NULL,
    dibuat TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'diterima'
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
    riwayat TEXT NOT NULL DEFAULT '[]'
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

PRODUK_AWAL = [("kopi susu", 18000, 12), ("americano", 15000, 8), ("roti bakar", 15000, 0)]


def buka(path: str = ":memory:") -> sqlite3.Connection:
    """Buka koneksi, buat tabel, isi produk contoh jika belum ada. Satu koneksi per thread."""
    conn = sqlite3.connect(path, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SKEMA)
    # Database lama (sebelum ada status pesanan) ditambah kolomnya.
    if "status" not in [k[1] for k in conn.execute("PRAGMA table_info(pesanan)")]:
        with conn:
            conn.execute("ALTER TABLE pesanan ADD COLUMN status TEXT NOT NULL DEFAULT 'diterima'")
    with conn:
        conn.executemany("INSERT OR IGNORE INTO produk VALUES (?, ?, ?)", PRODUK_AWAL)
    return conn
