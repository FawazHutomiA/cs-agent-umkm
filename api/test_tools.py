"""Tes tools Minggu 3 dan alat admin."""

import os
import sqlite3
import tempfile
import unittest

import admin
from db import buka
from llm import SYSTEM
from toko import DEKLARASI_TOOLS, Toko


class TesToolsBaru(unittest.TestCase):
    def setUp(self):
        self.conn = buka()
        self.toko = Toko(self.conn, "a")

    def pesan(self, toko):
        toko.catat_pesan_pelanggan("pesan")
        toko.siapkan_pesanan("americano", 1)
        toko.catat_pesan_pelanggan("ya")
        return toko.konfirmasi_pesanan()

    def test_cari_produk(self):
        semua = self.toko.cari_produk("")["produk"]
        self.assertEqual(len(semua), 14)
        self.assertTrue(all(p["kategori"] and p["deskripsi"] for p in semua))
        nama = [p["nama"] for p in self.toko.cari_produk("KOPI")["produk"]]
        self.assertIn("kopi susu", nama)
        self.assertIn("es kopi gula aren", nama)
        self.assertNotIn("matcha latte", nama)
        makanan = {p["nama"] for p in self.toko.cari_produk("makanan")["produk"]}
        self.assertEqual(makanan, {"croissant", "roti bakar", "pisang goreng", "kentang goreng"})
        for isi in ("%", "jus", "' OR 1=1 --"):
            self.assertEqual(self.toko.cari_produk(isi)["produk"], [])

    def test_status_hanya_milik_sendiri(self):
        self.pesan(self.toko)
        self.assertEqual(self.toko.cek_status_pesanan()["pesanan"][0]["status"], "menunggu pembayaran")
        self.assertEqual(Toko(self.conn, "b").cek_status_pesanan()["pesanan"], [])
        self.assertTrue(admin.ubah_status(self.conn, 1, "siap"))
        self.assertEqual(self.toko.cek_status_pesanan()["pesanan"][0]["status"], "siap")
        self.assertFalse(admin.ubah_status(self.conn, 1, "ngawur"))
        self.assertFalse(admin.ubah_status(self.conn, 99, "siap"))

    def test_eskalasi_tidak_ganda_dan_bisa_ditutup(self):
        satu = self.toko.eskalasi_ke_admin("kopi tumpah")
        dua = self.toko.eskalasi_ke_admin("minta refund")
        self.assertEqual(satu["nomor"], dua["nomor"])
        self.assertIn("kopi tumpah | minta refund", admin.ringkasan(self.conn))
        self.assertTrue(admin.tutup_eskalasi(self.conn, satu["nomor"]))
        self.assertFalse(admin.tutup_eskalasi(self.conn, satu["nomor"]))
        self.assertNotEqual(self.toko.eskalasi_ke_admin("lagi")["nomor"], satu["nomor"])
        self.assertIn("error", self.toko.eskalasi_ke_admin("  "))

    def test_semua_tool_terdaftar_bisa_dijalankan(self):
        contoh = {"nama": "americano", "jumlah": 1, "kata_kunci": "", "alasan": "x", "nomor": 3}
        for tool in DEKLARASI_TOOLS:
            argumen = {k: contoh[k] for k in tool["parameters"]["properties"]}
            hasil = self.toko.jalankan(tool["name"], argumen)
            self.assertNotIn("Tool tidak dikenal", hasil.get("error", ""))
            self.assertNotIn("Argumen tidak valid", hasil.get("error", ""))

    def test_meja_dipilih_sebelum_pesan(self):
        self.assertEqual(self.toko.pilih_meja(5)["meja"], 5)
        hasil = self.pesan(self.toko)
        self.assertEqual(hasil["meja"], 5)
        self.assertNotIn("catatan", hasil)
        self.assertEqual(self.toko.cek_status_pesanan()["pesanan"][0]["meja"], 5)
        self.assertIn("meja 5", admin.ringkasan(self.conn))

    def test_meja_dipilih_sesudah_pesan(self):
        hasil = self.pesan(self.toko)
        self.assertIsNone(hasil["meja"])
        self.assertIn("Meja belum dipilih", hasil["catatan"])
        self.assertIn("meja belum dipilih", admin.ringkasan(self.conn))
        self.assertEqual(self.toko.pilih_meja(7)["pesanan_aktif_dipindah"], 1)
        self.assertEqual(self.toko.cek_status_pesanan()["pesanan"][0]["meja"], 7)

    def test_pindah_meja_hanya_pesanan_aktif_milik_sendiri(self):
        self.toko.pilih_meja(1)
        self.pesan(self.toko)
        self.pesan(self.toko)
        admin.ubah_status(self.conn, 1, "selesai")
        lain = Toko(self.conn, "b")
        self.pesan(lain)
        self.assertEqual(self.toko.pilih_meja(2)["pesanan_aktif_dipindah"], 1)
        meja = {p["id"]: p["meja"] for p in self.toko.daftar_pesanan()}
        self.assertEqual(meja, {"ORD-001": 1, "ORD-002": 2})
        self.assertIsNone(lain.daftar_pesanan()[0]["meja"])

    def test_nomor_meja_tidak_valid(self):
        for nomor in (0, -1, 13, 2.5, "5", None, True):
            self.assertIn("error", self.toko.jalankan("pilih_meja", {"nomor": nomor}), nomor)
        self.assertIsNone(self.toko.meja())

    def test_faq_ada_di_system_prompt(self):
        self.assertIn("Jam buka", SYSTEM)

    def test_produk_lama_dilengkapi_tanpa_menimpa_harga_dan_stok(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "lama.db")
            lama = sqlite3.connect(path)
            lama.execute("CREATE TABLE produk (nama TEXT PRIMARY KEY, harga INTEGER NOT NULL, stok INTEGER NOT NULL)")
            lama.execute("INSERT INTO produk VALUES ('americano', 16000, 3)")
            lama.commit()
            lama.close()
            for _ in range(2):  # aman dijalankan berulang
                conn = buka(path)
                p = Toko(conn, "a").cek_produk("americano")
                self.assertEqual((p["harga"], p["stok"]), (16000, 3))
                baris = conn.execute("SELECT kategori, deskripsi FROM produk WHERE nama = 'americano'").fetchone()
                self.assertEqual(baris[0], "kopi")
                self.assertTrue(baris[1])
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM produk").fetchone()[0], 14)
                conn.close()

    def test_database_lama_dimigrasi(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "lama.db")
            lama = sqlite3.connect(path)
            lama.execute(
                "CREATE TABLE pesanan (id INTEGER PRIMARY KEY AUTOINCREMENT, pelanggan TEXT NOT NULL, "
                "nama TEXT NOT NULL, jumlah INTEGER NOT NULL, total INTEGER NOT NULL, "
                "dibuat TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
            )
            lama.execute(
                "INSERT INTO pesanan (pelanggan, nama, jumlah, total) VALUES ('a','americano',1,15000)"
            )
            lama.commit()
            lama.close()
            for _ in range(2):  # migrasi aman dijalankan berulang
                conn = buka(path)
                self.assertEqual(Toko(conn, "a").cek_status_pesanan()["pesanan"][0]["status"], "diterima")
                conn.close()


if __name__ == "__main__":
    unittest.main()
