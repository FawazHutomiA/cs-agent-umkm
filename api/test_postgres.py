"""Tes dukungan PostgreSQL.

Tes dengan database asli hanya jalan jika CS_TEST_DATABASE_URL diisi (pakai koneksi unpooled).
Tes itu bekerja di schema sementara lalu menghapusnya.
"""

import os
import secrets
import unittest
from contextlib import nullcontext
from unittest import mock

import admin
import db
import web_chat
from toko import Toko


class TesTerjemahan(unittest.TestCase):
    def test_skema(self):
        skema = db.skema_postgres()
        self.assertNotIn("AUTOINCREMENT", skema)
        self.assertNotIn("CURRENT_TIMESTAMP", skema)
        self.assertIn("GENERATED ALWAYS AS IDENTITY", skema)

    def test_placeholder_dan_transaksi(self):
        mentah = mock.Mock()
        mentah.transaction.return_value = nullcontext()
        conn = db.Postgres(mentah)
        with conn:
            conn.execute("SELECT * FROM t WHERE a = ? AND b = ?", (1, 2))
        mentah.execute.assert_called_with("SELECT * FROM t WHERE a = %s AND b = %s", (1, 2))
        conn.execute("SELECT 1")
        mentah.execute.assert_called_with("SELECT 1", None)


@unittest.skipUnless(os.getenv("CS_TEST_DATABASE_URL"), "CS_TEST_DATABASE_URL belum diisi")
class TesPostgresAsli(unittest.TestCase):
    def setUp(self):
        self.conn = db.buka(os.environ["CS_TEST_DATABASE_URL"])
        self.schema = "uji_" + secrets.token_hex(6)
        self.conn.execute(f"CREATE SCHEMA {self.schema}")
        self.addCleanup(self.conn.close)
        self.addCleanup(self.conn.execute, f"DROP SCHEMA {self.schema} CASCADE")
        self.conn.execute(f"SET search_path TO {self.schema}")
        db.siapkan_postgres(self.conn)

    def test_alur_lengkap(self):
        sesi = web_chat.sesi_baru()
        web_chat._catat_pemakaian(self.conn, sesi, "halo")
        with mock.patch.object(web_chat, "MAKS_PER_SESI_PER_JAM", 1):
            with self.assertRaises(web_chat.Ditolak):
                web_chat._catat_pemakaian(self.conn, sesi, "lagi")
        toko = Toko(self.conn, sesi)
        self.assertEqual(len(toko.cari_produk("")["produk"]), 3)
        toko.catat_pesan_pelanggan("pesan")
        toko.siapkan_pesanan("americano", 2)
        toko.catat_pesan_pelanggan("ya")
        self.assertEqual(toko.konfirmasi_pesanan()["id"], "ORD-001")
        self.assertEqual(toko.cek_produk("americano")["stok"], 6)
        self.assertEqual(toko.cek_status_pesanan()["pesanan"][0]["status"], "menunggu pembayaran")
        self.assertEqual(toko.eskalasi_ke_admin("satu")["nomor"], 1)
        self.assertEqual(toko.eskalasi_ke_admin("dua")["nomor"], 1)
        self.assertIn("satu | dua", admin.ringkasan(self.conn))
        toko.simpan_riwayat([{"type": "user_input"}])
        self.assertEqual(toko.ambil_riwayat(), [{"type": "user_input"}])


if __name__ == "__main__":
    unittest.main()
