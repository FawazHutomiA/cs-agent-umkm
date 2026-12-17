"""Tes pembayaran simulasi, alur status, struk, mode demo, dan halaman staf. Tanpa jaringan."""

import os
import tempfile
import unittest
from unittest import mock

import kasir
from db import buka
from test_agent import ClientPalsu
from toko import MENUNGGU_BAYAR, Toko

try:
    from fastapi.testclient import TestClient

    import main
except (ImportError, RuntimeError):
    main = None


def pesan(toko, nama="americano", jumlah=1):
    toko.catat_pesan_pelanggan("pesan")
    toko.siapkan_pesanan(nama, jumlah)
    toko.catat_pesan_pelanggan("ya")
    return toko.konfirmasi_pesanan()


def status(conn, nomor):
    return conn.execute("SELECT status FROM pesanan WHERE id = ?", (nomor,)).fetchone()[0]


def stok(conn, nama):
    return conn.execute("SELECT stok FROM produk WHERE nama = ?", (nama,)).fetchone()[0]


class TesPembayaran(unittest.TestCase):
    def setUp(self):
        self.conn = buka()
        self.toko = Toko(self.conn, "a")
        self.toko.pilih_meja(4)

    def test_pesanan_baru_menunggu_pembayaran(self):
        hasil = pesan(self.toko)
        self.assertEqual(hasil["status_pesanan"], MENUNGGU_BAYAR)
        self.assertIn("Bayar", hasil["pembayaran"])
        info = kasir.pesanan_saya(self.conn, "a")
        self.assertEqual(info["tagihan"], {"total": 15000, "jumlah": 1})

    def test_satu_pembayaran_untuk_beberapa_pesanan_lalu_struk(self):
        pesan(self.toko, "americano", 2)
        pesan(self.toko, "croissant", 1)
        b = kasir.buat_pembayaran(self.conn, "a", "qris", 4)
        self.assertEqual(b["total"], 2 * 15000 + 18000)
        self.assertIn(b["kode"], b["qr"])
        with self.assertRaises(kasir.Galat):  # struk belum ada sebelum lunas
            kasir.struk(self.conn, b["kode"], "a")
        kasir.simulasi_bayar(self.conn, "a", b["kode"])
        self.assertEqual({status(self.conn, 1), status(self.conn, 2)}, {"dibayar"})
        s = kasir.struk(self.conn, b["kode"], "a")
        self.assertEqual(s["total"], 48000)
        self.assertEqual(s["meja"], 4)
        self.assertEqual([(i["nama"], i["jumlah"], i["harga"]) for i in s["item"]],
                         [("americano", 2, 15000), ("croissant", 1, 18000)])
        info = kasir.pesanan_saya(self.conn, "a")
        self.assertEqual(info["tagihan"]["jumlah"], 0)
        self.assertIsNone(info["pembayaran"])
        self.assertEqual(info["pesanan"][0]["kode_bayar"], b["kode"])
        with self.assertRaises(kasir.Galat):  # tidak bisa dilunasi dua kali
            kasir.simulasi_bayar(self.conn, "a", b["kode"])

    def test_struk_dan_pembayaran_hanya_milik_sendiri(self):
        pesan(self.toko)
        b = kasir.buat_pembayaran(self.conn, "a", "qris", 4)
        with self.assertRaises(kasir.Galat):
            kasir.simulasi_bayar(self.conn, "b", b["kode"])
        kasir.simulasi_bayar(self.conn, "a", b["kode"])
        with self.assertRaises(kasir.Galat):
            kasir.struk(self.conn, b["kode"], "b")
        self.assertEqual(kasir.struk(self.conn, b["kode"])["kode"], b["kode"])  # staf

    def test_wajib_meja_dan_ada_tagihan(self):
        with self.assertRaises(kasir.Galat):
            kasir.buat_pembayaran(self.conn, "a", "qris", 4)  # belum ada pesanan
        pesan(self.toko)
        with self.assertRaises(kasir.Galat):
            kasir.buat_pembayaran(self.conn, "a", "qris", None)
        with self.assertRaises(kasir.Galat):
            kasir.buat_pembayaran(self.conn, "a", "kartu kredit", 4)

    def test_ganti_metode_membatalkan_pembayaran_lama(self):
        pesan(self.toko)
        lama = kasir.buat_pembayaran(self.conn, "a", "qris", 4)
        baru = kasir.buat_pembayaran(self.conn, "a", "tunai", 4)
        with self.assertRaises(kasir.Galat):
            kasir.simulasi_bayar(self.conn, "a", lama["kode"])
        self.assertEqual(kasir.pesanan_saya(self.conn, "a")["pembayaran"]["kode"], baru["kode"])

    def test_tunai_dikonfirmasi_kasir(self):
        pesan(self.toko)
        b = kasir.buat_pembayaran(self.conn, "a", "tunai", 4)
        with mock.patch.dict(os.environ, {"DEMO_OTOMATIS": "0"}):
            with self.assertRaises(kasir.Galat):
                kasir.simulasi_bayar(self.conn, "a", b["kode"])
        kasir.terima_tunai(self.conn, b["kode"])
        self.assertEqual(status(self.conn, 1), "dibayar")

    def test_batal_mengembalikan_stok_dan_hanya_sebelum_bayar(self):
        awal = stok(self.conn, "americano")
        pesan(self.toko, "americano", 2)
        b = kasir.buat_pembayaran(self.conn, "a", "qris", 4)
        with self.assertRaises(kasir.Galat):
            kasir.batalkan_pesanan(self.conn, "b", 1)  # bukan miliknya
        kasir.batalkan_pesanan(self.conn, "a", 1)
        self.assertEqual(stok(self.conn, "americano"), awal)
        with self.assertRaises(kasir.Galat):  # pembayarannya ikut batal
            kasir.simulasi_bayar(self.conn, "a", b["kode"])
        pesan(self.toko)
        b = kasir.buat_pembayaran(self.conn, "a", "qris", 4)
        kasir.simulasi_bayar(self.conn, "a", b["kode"])
        with self.assertRaises(kasir.Galat):
            kasir.batalkan_pesanan(self.conn, "a", 2)


class TesStatus(unittest.TestCase):
    def setUp(self):
        self.conn = buka()
        toko = Toko(self.conn, "a")
        toko.pilih_meja(2)
        pesan(toko)
        b = kasir.buat_pembayaran(self.conn, "a", "qris", 2)
        kasir.simulasi_bayar(self.conn, "a", b["kode"])

    def test_staf_maju_satu_langkah(self):
        with mock.patch.dict(os.environ, {"DEMO_OTOMATIS": "0"}):
            with self.assertRaises(kasir.Galat):
                kasir.ubah_status_staf(self.conn, 1, "selesai")  # tidak boleh lompat
            for s in ("diproses", "siap", "selesai"):
                kasir.ubah_status_staf(self.conn, 1, s)
                self.assertEqual(status(self.conn, 1), s)
            with self.assertRaises(kasir.Galat):
                kasir.ubah_status_staf(self.conn, 1, "dibatalkan")

    def test_staf_membatalkan_pesanan_dibayar_tanpa_mengembalikan_stok(self):
        sisa = stok(self.conn, "americano")
        kasir.ubah_status_staf(self.conn, 1, "dibatalkan")
        self.assertEqual(status(self.conn, 1), "dibatalkan")
        self.assertEqual(stok(self.conn, "americano"), sisa)

    def test_mode_demo_memajukan_status_setelah_jeda(self):
        kasir.majukan_otomatis(self.conn)
        self.assertEqual(status(self.conn, 1), "dibayar")  # jeda belum lewat
        mundur = lambda detik: self.conn.execute(  # noqa: E731
            "UPDATE pesanan SET status_diubah = ? WHERE id = 1", (kasir.waktu(detik),)
        )
        for berikut in ("diproses", "siap", "selesai"):
            mundur(120)
            kasir.majukan_otomatis(self.conn)
            self.assertEqual(status(self.conn, 1), berikut)
        with mock.patch.dict(os.environ, {"DEMO_OTOMATIS": "0"}):
            self.conn.execute("UPDATE pesanan SET status = 'dibayar' WHERE id = 1")
            mundur(120)
            kasir.majukan_otomatis(self.conn)
            self.assertEqual(status(self.conn, 1), "dibayar")

    def test_papan_staf(self):
        papan = kasir.papan_staf(self.conn)
        self.assertEqual(papan["pesanan"][0]["meja"], 2)
        self.assertEqual(len(papan["lunas_terakhir"]), 1)


class TesLoginStaf(unittest.TestCase):
    def setUp(self):
        self.conn = buka()

    def test_tanpa_password_dimatikan(self):
        with mock.patch.dict(os.environ, {"STAFF_PASSWORD": ""}):
            with self.assertRaises(kasir.Galat) as e:
                kasir.masuk_staf(self.conn, "apa saja")
            self.assertEqual(e.exception.kode, 503)
            self.assertFalse(kasir.staf_valid(self.conn, "token"))

    def test_masuk_keluar_dan_batas_percobaan(self):
        with mock.patch.dict(os.environ, {"STAFF_PASSWORD": "rahasia-uji"}):
            with self.assertRaises(kasir.Galat):
                kasir.masuk_staf(self.conn, "salah")
            token = kasir.masuk_staf(self.conn, "rahasia-uji")
            self.assertTrue(kasir.staf_valid(self.conn, token))
            self.assertFalse(kasir.staf_valid(self.conn, token + "x"))
            kasir.keluar_staf(self.conn, token)
            self.assertFalse(kasir.staf_valid(self.conn, token))
            for _ in range(kasir.MAKS_GAGAL_LOGIN):
                with self.assertRaises(kasir.Galat):
                    kasir.masuk_staf(self.conn, "salah")
            with self.assertRaises(kasir.Galat) as e:  # password benar pun ditolak sementara
                kasir.masuk_staf(self.conn, "rahasia-uji")
            self.assertEqual(e.exception.kode, 429)


@unittest.skipUnless(main, "FastAPI atau httpx belum terpasang")
class TesHttpKasir(unittest.TestCase):
    def test_alur_bayar_dan_staf(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {"WEB_DB_PATH": os.path.join(folder, "w.db"), "DATABASE_URL": "",
                   "GEMINI_API_KEY": "palsu", "STAFF_PASSWORD": "rahasia-uji"}
            with mock.patch.dict(os.environ, env), mock.patch.object(main, "buat_client", ClientPalsu):
                with TestClient(main.app) as http:
                    self.assertEqual(http.get("/api/pesanan").json()["pesanan"], [])
                    self.assertEqual(http.post("/api/bayar", json={"metode": "qris"}).status_code, 400)
                    http.post("/api/meja", json={"nomor": 3})
                    sesi = http.cookies["sesi"]
                    conn = buka(env["WEB_DB_PATH"])
                    pesan(Toko(conn, sesi), "kopi susu", 2)
                    conn.close()
                    info = http.get("/api/pesanan").json()
                    self.assertEqual(info["tagihan"]["total"], 36000)
                    b = http.post("/api/bayar", json={"metode": "tunai"}).json()
                    self.assertIsNone(b["qr"])

                    # staf
                    self.assertEqual(http.get("/api/staf/papan").status_code, 401)
                    self.assertEqual(http.post("/api/staf/masuk", json={"password": "salah"}).status_code, 401)
                    self.assertEqual(http.post("/api/staf/masuk", json={"password": "rahasia-uji"}).status_code, 200)
                    papan = http.get("/api/staf/papan").json()
                    self.assertEqual(papan["tunai_menunggu"][0]["kode"], b["kode"])
                    self.assertEqual(http.post(f"/api/staf/bayar/{b['kode']}/terima").status_code, 200)
                    r = http.post("/api/staf/pesanan/1/status", json={"status": "diproses"})
                    self.assertEqual(r.json()["status"], "diproses")
                    self.assertEqual(http.get(f"/api/struk/{b['kode']}").json()["total"], 36000)
                    self.assertEqual(http.get(f"/api/staf/struk/{b['kode']}").status_code, 200)
                    http.post("/api/staf/keluar")
                    self.assertEqual(http.get("/api/staf/papan").status_code, 401)

                    # sesi lain tidak bisa melihat struk ini
                    http.cookies.clear()
                    self.assertEqual(http.get(f"/api/struk/{b['kode']}").status_code, 400)
                    http.post("/api/meja", json={"nomor": 1})
                    self.assertEqual(http.get(f"/api/struk/{b['kode']}").status_code, 404)


if __name__ == "__main__":
    unittest.main()
