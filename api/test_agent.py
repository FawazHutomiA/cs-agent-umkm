"""Tes tanpa API key dan tanpa SDK: python -m unittest -v"""

import unittest
from types import SimpleNamespace

from llm import MAKS_LANGKAH, PESAN_GAGAL, jawab
from toko import Toko


class Langkah(SimpleNamespace):
    def model_dump(self, **_):
        return dict(vars(self))


class ClientPalsu:
    def __init__(self, *balasan):
        self.balasan, self.permintaan = list(balasan), []
        self.interactions = self

    def create(self, **kw):
        self.permintaan.append({**kw, "input": list(kw["input"])})
        return self.balasan.pop(0)


def panggil(nama, argumen):
    langkah = Langkah(type="function_call", id="c1", name=nama, arguments=argumen)
    return SimpleNamespace(steps=[langkah], output_text="")


def teks(isi):
    return SimpleNamespace(steps=[Langkah(type="model_output")], output_text=isi)


class TesToko(unittest.TestCase):
    def setUp(self):
        self.toko = Toko()
        self.toko.catat_pesan_pelanggan("pesan 2 kopi susu ya")

    def test_total_dihitung_server(self):
        self.assertEqual(self.toko.siapkan_pesanan("Kopi Susu", 2)["total"], 36000)

    def test_tidak_bisa_konfirmasi_di_giliran_yang_sama(self):
        self.toko.siapkan_pesanan("kopi susu", 2)
        self.assertIn("error", self.toko.konfirmasi_pesanan())
        self.assertEqual(self.toko.daftar_pesanan(), [])

    def test_penolakan_tidak_membuat_pesanan(self):
        self.toko.siapkan_pesanan("kopi susu", 2)
        self.toko.catat_pesan_pelanggan("tidak jadi")
        self.assertIn("error", self.toko.konfirmasi_pesanan())

    def test_setuju_membuat_satu_pesanan(self):
        self.toko.siapkan_pesanan("kopi susu", 2)
        self.toko.catat_pesan_pelanggan("ya")
        self.assertEqual(self.toko.konfirmasi_pesanan()["id"], "ORD-001")
        self.assertIn("error", self.toko.konfirmasi_pesanan())
        self.assertEqual(self.toko.cek_produk("kopi susu")["stok"], 10)

    def test_jumlah_dan_stok_divalidasi(self):
        for jumlah in (0, -1, 1.5, "2", 99):
            self.assertIn("error", self.toko.siapkan_pesanan("kopi susu", jumlah), jumlah)
        self.assertIn("error", self.toko.siapkan_pesanan("roti bakar", 1))

    def test_tool_dan_argumen_salah(self):
        self.assertIn("error", self.toko.jalankan("hapus_semua", {}))
        self.assertIn("error", self.toko.jalankan("cek_produk", {"x": 1}))


class TesAgentLoop(unittest.TestCase):
    def test_hasil_tool_dikirim_balik(self):
        client = ClientPalsu(panggil("cek_produk", {"nama": "americano"}), teks("Rp15.000"))
        riwayat = []
        self.assertEqual(jawab(client, Toko(), riwayat, "harga americano?"), "Rp15.000")
        hasil = client.permintaan[1]["input"][-1]
        self.assertEqual((hasil["type"], hasil["call_id"]), ("function_result", "c1"))
        self.assertEqual(len(riwayat), 4)

    def test_berhenti_di_batas_langkah(self):
        client = ClientPalsu(*[panggil("cek_produk", {"nama": "americano"})] * MAKS_LANGKAH)
        riwayat = []
        self.assertEqual(jawab(client, Toko(), riwayat, "halo"), PESAN_GAGAL)
        self.assertEqual(riwayat, [])


if __name__ == "__main__":
    unittest.main()
