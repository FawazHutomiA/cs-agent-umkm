"""Tes webhook dan antrian tanpa jaringan."""

import hashlib
import hmac
import os
import tempfile
import unittest

import antrian
import wa
from db import buka
from llm import PESAN_GAGAL
from test_agent import ClientPalsu, panggil, teks
from toko import MAKS_GILIRAN_RIWAYAT, Toko


def payload(*pesan, nomor_id="111"):
    nilai = {"metadata": {"phone_number_id": nomor_id}, "messages": list(pesan)}
    return {"entry": [{"changes": [{"field": "messages", "value": nilai}]}]}


def masuk(id_pesan, isi="halo", pelanggan="628000"):
    return {"id": id_pesan, "pelanggan": pelanggan, "nomor": pelanggan, "teks": isi}


class TesProtokol(unittest.TestCase):
    def test_signature(self):
        body = b'{"a":1}'
        sah = "sha256=" + hmac.new(b"rahasia", body, hashlib.sha256).hexdigest()
        self.assertTrue(wa.signature_valid("rahasia", body, sah))
        for secret, isi, header in (
            ("rahasia", body + b" ", sah),
            ("lain", body, sah),
            ("rahasia", body, None),
            ("rahasia", body, "sha256=é"),
            ("", body, sah),
        ):
            self.assertFalse(wa.signature_valid(secret, isi, header))

    def test_baca_pesan(self):
        data = payload(
            {"id": "a", "from": "628", "type": "text", "text": {"body": "hai"}},
            {"id": "b", "from_user_id": "ID.9", "type": "image"},
        )
        a, b = wa.baca_pesan(data, "111")
        self.assertEqual((a["pelanggan"], a["teks"]), ("628", "hai"))
        self.assertEqual((b["pelanggan"], b["nomor"], b["teks"]), ("ID.9", None, None))
        self.assertEqual(wa.baca_pesan(data, "999"), [])
        self.assertEqual(wa.baca_pesan({"entry": [{"changes": [{"value": {}}]}]}, "111"), [])

    def test_tujuan_kirim(self):
        self.assertEqual(wa.isi_kirim("ID.9", "628", "x")["to"], "628")
        self.assertEqual(wa.isi_kirim("ID.9", None, "x")["recipient"], "ID.9")


class TesAntrian(unittest.TestCase):
    def setUp(self):
        self.conn = buka()
        self.terkirim = []

    def kirim(self, pelanggan, nomor, isi):
        self.terkirim.append((pelanggan, isi))

    def test_kiriman_ulang_diabaikan(self):
        self.assertTrue(antrian.simpan(self.conn, masuk("a")))
        self.assertFalse(antrian.simpan(self.conn, masuk("a")))
        self.assertTrue(antrian.proses_satu(self.conn, ClientPalsu(teks("Hai")), self.kirim))
        self.assertFalse(antrian.proses_satu(self.conn, ClientPalsu(), self.kirim))
        self.assertEqual(self.terkirim, [("628000", "Hai")])

    def test_batas_per_jam(self):
        for i in range(antrian.MAKS_PESAN_PER_JAM):
            self.assertTrue(antrian.simpan(self.conn, masuk(str(i))))
        self.assertFalse(antrian.simpan(self.conn, masuk("lebih")))
        self.assertTrue(antrian.simpan(self.conn, masuk("lain", pelanggan="629")))

    def test_pesanan_lewat_dua_pesan_dan_pelanggan_terpisah(self):
        antrian.simpan(self.conn, masuk("a", "pesan 2 kopi susu"))
        antrian.simpan(self.conn, masuk("b", "ya"))
        client = ClientPalsu(
            panggil("siapkan_pesanan", {"nama": "kopi susu", "jumlah": 2}),
            teks("Total Rp36.000, balas ya"),
            panggil("konfirmasi_pesanan", {}),
            teks("Pesanan dibuat"),
        )
        antrian.proses_satu(self.conn, client, self.kirim)
        antrian.proses_satu(self.conn, client, self.kirim)
        self.assertEqual(Toko(self.conn, "628000").daftar_pesanan()[0]["total"], 36000)
        self.assertEqual(Toko(self.conn, "629").daftar_pesanan(), [])
        self.assertEqual(Toko(self.conn, "629").ambil_riwayat(), [])

    def test_error_agent_tetap_membalas(self):
        antrian.simpan(self.conn, masuk("a"))
        with self.assertLogs("cs-agent", "ERROR"):
            antrian.proses_satu(self.conn, ClientPalsu(), self.kirim)
        self.assertEqual(self.terkirim, [("628000", PESAN_GAGAL)])

    def test_riwayat_dipotong_di_awal_giliran(self):
        toko = Toko(self.conn)
        riwayat = [{"type": t} for _ in range(15) for t in ("user_input", "model_output")]
        toko.simpan_riwayat(riwayat)
        tersimpan = toko.ambil_riwayat()
        self.assertEqual(len(tersimpan), MAKS_GILIRAN_RIWAYAT * 2)
        self.assertEqual(tersimpan[0]["type"], "user_input")

    def test_data_bertahan_setelah_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "t.db")
            conn = buka(path)
            toko = Toko(conn)
            toko.catat_pesan_pelanggan("pesan")
            toko.siapkan_pesanan("americano", 1)
            toko.catat_pesan_pelanggan("ya")
            toko.konfirmasi_pesanan()
            conn.close()
            conn = buka(path)
            self.assertEqual(Toko(conn).cek_produk("americano")["stok"], 7)
            self.assertEqual(len(Toko(conn).daftar_pesanan()), 1)
            conn.close()


if __name__ == "__main__":
    unittest.main()
