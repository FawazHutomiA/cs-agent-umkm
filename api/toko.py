"""Logika toko di atas database. Tidak bergantung pada penyedia LLM mana pun."""

import json
import re

from db import buka, waktu

SETUJU = {"ya", "iya", "yes", "ok", "oke", "okay", "betul", "benar", "setuju", "lanjut", "jadi", "gas"}
BATAL = {"tidak", "nggak", "enggak", "gak", "ga", "jangan", "batal", "bukan", "belum"}
MAKS_GILIRAN_RIWAYAT = 10
JUMLAH_MEJA = 12  # meja bernomor 1 sampai JUMLAH_MEJA
# Alur status pesanan. "diterima" hanya ada di pesanan lama (sebelum ada pembayaran).
MENUNGGU_BAYAR = "menunggu pembayaran"
ALUR_STATUS = (MENUNGGU_BAYAR, "dibayar", "diproses", "siap", "selesai")
STATUS_AKTIF = (MENUNGGU_BAYAR, "dibayar", "diterima", "diproses", "siap")  # belum selesai/dibatalkan
CARA_BAYAR = "Bayar lewat tombol Bayar di layar (QRIS) atau tunai di kasir dengan kode pembayaran."


class Toko:
    """Toko dilihat dari satu pelanggan. Semua keadaan disimpan di database."""

    def __init__(self, conn=None, pelanggan: str = "terminal"):
        self.conn = conn or buka()
        self.pelanggan = pelanggan
        with self.conn:
            self.conn.execute(
                "INSERT INTO pelanggan (id) VALUES (?) ON CONFLICT (id) DO NOTHING", (pelanggan,)
            )

    def _kolom(self, kolom: str):
        sql = f"SELECT {kolom} FROM pelanggan WHERE id = ?"  # nama kolom dari kode, bukan input
        return self.conn.execute(sql, (self.pelanggan,)).fetchone()[0]

    def _set_draf(self, draf: dict | None) -> None:
        nilai = json.dumps(draf) if draf else None
        self.conn.execute("UPDATE pelanggan SET draf = ? WHERE id = ?", (nilai, self.pelanggan))

    def ambil_riwayat(self) -> list:
        return json.loads(self._kolom("riwayat"))

    def simpan_riwayat(self, riwayat: list) -> None:
        """Simpan beberapa giliran terakhir. Dipotong tepat di awal pesan pelanggan."""
        awal = [i for i, s in enumerate(riwayat) if s.get("type") == "user_input"]
        if len(awal) > MAKS_GILIRAN_RIWAYAT:
            riwayat = riwayat[awal[-MAKS_GILIRAN_RIWAYAT]:]
        with self.conn:
            self.conn.execute(
                "UPDATE pelanggan SET riwayat = ? WHERE id = ?",
                (json.dumps(riwayat), self.pelanggan),
            )

    def daftar_pesanan(self) -> list:
        baris = self.conn.execute(
            "SELECT id, nama, jumlah, total, meja FROM pesanan WHERE pelanggan = ? ORDER BY id",
            (self.pelanggan,),
        )
        return [
            {"id": f"ORD-{i:03d}", "nama": n, "jumlah": j, "total": t, "meja": m}
            for i, n, j, t, m in baris
        ]

    def meja(self) -> int | None:
        return self._kolom("meja")

    def pilih_meja(self, nomor: int) -> dict:
        """Simpan nomor meja pelanggan dan pasang ke pesanannya yang masih aktif.

        Bisa dipanggil sebelum atau sesudah memesan; pindah meja juga memindahkan pesanan aktif.
        """
        sah = isinstance(nomor, (int, float)) and not isinstance(nomor, bool)
        if not sah or nomor != int(nomor) or not 1 <= nomor <= JUMLAH_MEJA:
            return {"error": f"Nomor meja harus angka 1 sampai {JUMLAH_MEJA}"}
        nomor = int(nomor)
        tanda =", ".join("?" * len(STATUS_AKTIF))
        with self.conn:
            self.conn.execute("UPDATE pelanggan SET meja = ? WHERE id = ?", (nomor, self.pelanggan))
            ubah = self.conn.execute(
                f"UPDATE pesanan SET meja = ? WHERE pelanggan = ? AND status IN ({tanda})",
                (nomor, self.pelanggan, *STATUS_AKTIF),
            )
        return {"status": "meja dipilih", "meja": nomor, "pesanan_aktif_dipindah": ubah.rowcount}

    def catat_pesan_pelanggan(self, teks: str) -> None:
        """Dipanggil kode aplikasi (bukan model) untuk tiap pesan pelanggan."""
        with self.conn:
            self.conn.execute(
                "UPDATE pelanggan SET giliran = giliran + 1, pesan_terakhir = ? WHERE id = ?",
                (teks, self.pelanggan),
            )

    def cek_produk(self, nama: str) -> dict:
        kunci = nama.strip().lower()
        baris = self.conn.execute(
            "SELECT harga, stok FROM produk WHERE nama = ?", (kunci,)
        ).fetchone()
        if not baris:
            semua = [n for (n,) in self.conn.execute("SELECT nama FROM produk ORDER BY nama")]
            return {"error": "Produk tidak ditemukan", "produk_tersedia": semua}
        return {"nama": kunci, "harga": baris[0], "stok": baris[1]}

    def cari_produk(self, kata_kunci: str) -> dict:
        """Cari berdasarkan potongan nama. Kata kunci kosong menampilkan semua produk."""
        kunci = kata_kunci.strip().lower()
        baris = self.conn.execute(
            "SELECT nama, harga, stok, kategori, deskripsi FROM produk ORDER BY kategori, nama"
        )
        return {
            "produk": [
                {"nama": n, "harga": h, "stok": s, "kategori": k, "deskripsi": d}
                for n, h, s, k, d in baris
                if kunci in n or kunci == k
            ]
        }

    def cek_status_pesanan(self) -> dict:
        """Hanya pesanan milik pelanggan ini; tidak menerima ID dari model."""
        baris = self.conn.execute(
            "SELECT id, nama, jumlah, total, status, meja FROM pesanan "
            "WHERE pelanggan = ? ORDER BY id DESC LIMIT 5",
            (self.pelanggan,),
        )
        return {
            "meja_dipilih": self.meja(),
            "cara_bayar": CARA_BAYAR,
            "alur_status": list(ALUR_STATUS),
            "pesanan": [
                {"id": f"ORD-{i:03d}", "nama": n, "jumlah": j, "total": t, "status": s, "meja": m}
                for i, n, j, t, s, m in baris
            ],
        }

    def eskalasi_ke_admin(self, alasan: str) -> dict:
        """Catat permintaan bantuan admin. Satu eskalasi terbuka per pelanggan."""
        alasan = alasan.strip()[:500]
        if not alasan:
            return {"error": "Alasan wajib diisi"}
        with self.conn:
            ada = self.conn.execute(
                "SELECT id FROM eskalasi WHERE pelanggan = ? AND status = 'terbuka'",
                (self.pelanggan,),
            ).fetchone()
            if ada:
                self.conn.execute(
                    "UPDATE eskalasi SET alasan = substr(alasan || ' | ' || ?, 1, 2000) WHERE id = ?",
                    (alasan, ada[0]),
                )
                return {"status": "sudah tercatat, catatan ditambahkan", "nomor": ada[0]}
            nomor = self.conn.execute(
                "INSERT INTO eskalasi (pelanggan, alasan) VALUES (?, ?) RETURNING id",
                (self.pelanggan, alasan),
            ).fetchall()[0][0]
        return {"status": "tercatat untuk admin", "nomor": nomor}

    def siapkan_pesanan(self, nama: str, jumlah: int) -> dict:
        with self.conn:
            self._set_draf(None)
        p = self.cek_produk(nama)
        if "error" in p:
            return p
        if not isinstance(jumlah, (int, float)) or jumlah != int(jumlah) or jumlah < 1:
            return {"error": "Jumlah harus bilangan bulat minimal 1"}
        jumlah = int(jumlah)
        if jumlah > p["stok"]:
            return {"error": "Stok kurang", "stok": p["stok"]}
        draf = {"nama": p["nama"], "jumlah": jumlah, "total": p["harga"] * jumlah}
        with self.conn:
            self._set_draf({**draf, "giliran": self._kolom("giliran")})
        return {"status": "menunggu konfirmasi pelanggan", **draf, "meja": self.meja()}

    def konfirmasi_pesanan(self) -> dict:
        """Guardrail: hanya jalan jika pelanggan menyetujui SETELAH draf dibuat."""
        mentah = self._kolom("draf")
        if not mentah:
            return {"error": "Belum ada draf pesanan"}
        draf = json.loads(mentah)
        kata = set(re.findall(r"[a-z]+", self._kolom("pesan_terakhir").lower()))
        if self._kolom("giliran") <= draf["giliran"] or not kata & SETUJU or kata & BATAL:
            return {"error": "Pelanggan belum setuju. Tanyakan dan minta balasan 'ya'."}

        with self.conn:  # stok, pesanan, dan draf berubah dalam satu transaksi
            # Draf diklaim dulu agar dua permintaan bersamaan tidak membuat pesanan ganda.
            klaim = self.conn.execute(
                "UPDATE pelanggan SET draf = NULL WHERE id = ? AND draf = ?",
                (self.pelanggan, mentah),
            )
            if klaim.rowcount == 0:
                return {"error": "Draf sudah diproses"}
            kurangi = self.conn.execute(
                "UPDATE produk SET stok = stok - ? WHERE nama = ? AND stok >= ?",
                (draf["jumlah"], draf["nama"], draf["jumlah"]),
            )
            if kurangi.rowcount == 0:
                return {"error": "Stok sudah berubah dan tidak cukup"}
            meja = self.meja()
            nomor = self.conn.execute(
                "INSERT INTO pesanan (pelanggan, nama, jumlah, total, meja, status, status_diubah) "
                "VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING id",
                (self.pelanggan, draf["nama"], draf["jumlah"], draf["total"], meja, MENUNGGU_BAYAR, waktu()),
            ).fetchall()[0][0]
        hasil = {
            "status": "pesanan dibuat",
            "status_pesanan": MENUNGGU_BAYAR,
            "id": f"ORD-{nomor:03d}",
            "nama": draf["nama"],
            "jumlah": draf["jumlah"],
            "total": draf["total"],
            "meja": meja,
            "pembayaran": CARA_BAYAR,
        }
        if meja is None:
            hasil["catatan"] = "Meja belum dipilih. Minta pelanggan memilih nomor meja."
        return hasil

    def jalankan(self, nama_tool: str, argumen: dict) -> dict:
        """Satu-satunya pintu pemanggilan tool dari agent."""
        tools = {
            "cek_produk": self.cek_produk,
            "siapkan_pesanan": self.siapkan_pesanan,
            "konfirmasi_pesanan": self.konfirmasi_pesanan,
            "cari_produk": self.cari_produk,
            "cek_status_pesanan": self.cek_status_pesanan,
            "eskalasi_ke_admin": self.eskalasi_ke_admin,
            "pilih_meja": self.pilih_meja,
        }
        if nama_tool not in tools:
            return {"error": f"Tool tidak dikenal: {nama_tool}"}
        try:
            return tools[nama_tool](**(argumen or {}))
        except (TypeError, AttributeError) as e:
            return {"error": f"Argumen tidak valid: {e}"}


def _tool(nama: str, deskripsi: str, properti: dict) -> dict:
    return {
        "type": "function",
        "name": nama,
        "description": deskripsi,
        "parameters": {"type": "object", "properties": properti, "required": list(properti)},
    }


_NAMA = {"type": "string", "description": "Nama produk"}

DEKLARASI_TOOLS = [
    _tool("cek_produk", "Cek harga dan stok produk.", {"nama": _NAMA}),
    _tool(
        "siapkan_pesanan",
        "Buat draf pesanan dan hitung total. Belum memesan.",
        {"nama": _NAMA, "jumlah": {"type": "integer", "description": "Minimal 1"}},
    ),
    _tool("konfirmasi_pesanan", "Simpan draf setelah pelanggan membalas setuju.", {}),
    _tool(
        "cari_produk",
        "Cari produk atau tampilkan menu beserta harga, stok, kategori, dan deskripsi.",
        {
            "kata_kunci": {
                "type": "string",
                "description": "Potongan nama, atau kategori (kopi, non-kopi, makanan); kosong untuk semua",
            }
        },
    ),
    _tool("cek_status_pesanan", "Lihat pesanan terakhir pelanggan ini beserta statusnya.", {}),
    _tool(
        "pilih_meja",
        "Simpan nomor meja pelanggan; pesanan aktifnya ikut diantar ke meja ini. "
        "Panggil hanya jika pelanggan menyebut nomor mejanya sendiri.",
        {"nomor": {"type": "integer", "description": f"Nomor meja 1 sampai {JUMLAH_MEJA}"}},
    ),
    _tool(
        "eskalasi_ke_admin",
        "Teruskan ke admin manusia: komplain, refund, pembatalan pesanan yang sudah dibayar, "
        "minta bicara dengan orang, permintaan khusus yang perlu keputusan toko, atau info toko "
        "yang tidak ada di FAQ dan tool lain. Jangan dipakai untuk pertanyaan umum soal kopi.",
        {"alasan": {"type": "string", "description": "Ringkasan masalah pelanggan"}},
    ),
]
