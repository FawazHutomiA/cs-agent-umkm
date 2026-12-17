"""Tes web chat tanpa jaringan. Tes HTTP dilewati jika FastAPI atau httpx belum terpasang."""

import os
import tempfile
import unittest
from unittest import mock

import web_chat
from db import buka
from llm import PESAN_GAGAL
from test_agent import ClientPalsu, panggil, teks

try:
    from fastapi.testclient import TestClient

    import main
except (ImportError, RuntimeError):
    main = None


class TesWebChat(unittest.TestCase):
    def setUp(self):
        self.conn, self.sesi = buka(), web_chat.sesi_baru()

    def test_balasan_dan_jejak(self):
        client = ClientPalsu(panggil("cek_produk", {"nama": "americano"}), teks("Rp15.000"))
        hasil = web_chat.balas(self.conn, client, self.sesi, "harga americano?")
        self.assertEqual(hasil["balasan"], "Rp15.000")
        self.assertEqual(hasil["jejak"][0]["tool"], "cek_produk")

    def test_error_tidak_bocor(self):
        with self.assertLogs("cs-agent", "ERROR"):
            hasil = web_chat.balas(self.conn, ClientPalsu(), self.sesi, "halo")
        self.assertEqual(hasil["balasan"], PESAN_GAGAL)

    def test_pesan_kosong_atau_terlalu_panjang(self):
        for isi in ("  ", "a" * (web_chat.MAKS_PANJANG + 1)):
            with self.assertRaises(web_chat.Ditolak):
                web_chat.balas(self.conn, ClientPalsu(), self.sesi, isi)

    def test_batas_sesi_dan_harian(self):
        client = ClientPalsu(*[teks("ok")] * 10)
        with mock.patch.object(web_chat, "MAKS_PER_SESI_PER_JAM", 1):
            web_chat.balas(self.conn, client, self.sesi, "a")
            with self.assertRaises(web_chat.Ditolak):
                web_chat.balas(self.conn, client, self.sesi, "b")
        with mock.patch.object(web_chat, "MAKS_PER_HARI", 1):
            with self.assertRaises(web_chat.Ditolak):
                web_chat.balas(self.conn, client, web_chat.sesi_baru(), "c")

    def test_sesi_valid(self):
        self.assertTrue(web_chat.sesi_valid(self.sesi))
        for palsu in (None, "", "terminal", "628000", self.sesi + "x"):
            self.assertFalse(web_chat.sesi_valid(palsu))


@unittest.skipUnless(main, "FastAPI atau httpx belum terpasang")
class TesHttp(unittest.TestCase):
    def test_alur_http(self):
        palsu = ClientPalsu(teks("Halo!"))
        with tempfile.TemporaryDirectory() as folder:
            # DATABASE_URL dikosongkan agar tes tidak pernah menyentuh database produksi.
            env = {"WEB_DB_PATH": os.path.join(folder, "w.db"), "DATABASE_URL": "", "GEMINI_API_KEY": "palsu"}
            with mock.patch.dict(os.environ, env), mock.patch.object(main, "buat_client", lambda: palsu):
                with TestClient(main.app) as http:
                    self.assertEqual(http.get("/api/health").json(), {"ok": True})
                    r = http.post("/api/chat", json={"teks": "halo"})
                    self.assertEqual(r.json()["balasan"], "Halo!")
                    self.assertIn("HttpOnly", r.headers["set-cookie"])
                    self.assertEqual(http.post("/api/chat", json={"teks": " "}).status_code, 400)
                    menu = http.get("/api/menu").json()["produk"]
                    self.assertEqual(len(menu), 14)
                    self.assertEqual(set(menu[0]), {"nama", "harga", "stok", "kategori", "deskripsi"})
                    self.assertNotIn("set-cookie", http.get("/api/menu").headers)
                    self.assertEqual(http.get("/api/meja").json(), {"meja": None, "jumlah_meja": 12})
                    r = http.post("/api/meja", json={"nomor": 4})
                    self.assertEqual(r.json(), {"meja": 4, "pesanan_aktif_dipindah": 0})
                    self.assertEqual(http.get("/api/meja").json()["meja"], 4)
                    self.assertEqual(http.post("/api/meja", json={"nomor": 99}).status_code, 400)
                    self.assertEqual(http.post("/api/reset").status_code, 200)
                    self.assertEqual(http.get("/api/meja").json()["meja"], 4)  # sesi tetap
                    http.cookies.clear()
                    self.assertIsNone(http.get("/api/meja").json()["meja"])


if __name__ == "__main__":
    unittest.main()
