"""Satu-satunya file yang bergantung pada penyedia LLM (Gemini Interactions API)."""

import json
from pathlib import Path

MODEL = "gemini-3.5-flash-lite"
MAKS_LANGKAH = 6
PESAN_GAGAL = "Maaf, saya belum bisa memproses itu. Coba lagi sebentar lagi ya."

SYSTEM = (
    "Kamu CS toko Tom Kopi. Jawab singkat dan ramah dalam bahasa Indonesia, "
    "dalam teks biasa tanpa format markdown (tanpa tanda bintang atau pagar). "
    "Hanya bahas urusan toko. Harga, stok, dan total hanya boleh dari hasil tool. "
    "Alur pesanan: panggil siapkan_pesanan, sebutkan total, minta pelanggan membalas 'ya', "
    "lalu panggil konfirmasi_pesanan. "
    "Untuk menu gunakan cari_produk, untuk status gunakan cek_status_pesanan. "
    "Pesanan diantar ke meja. Pelanggan boleh memilih nomor meja sebelum atau sesudah memesan, "
    "lewat tombol meja di layar atau dengan menyebutkannya; jika disebut, panggil pilih_meja. "
    "Jika hasil tool menunjukkan meja belum dipilih, minta pelanggan memilih nomor meja. "
    "Setelah pesanan dibuat statusnya 'menunggu pembayaran'. Pembayaran dilakukan pelanggan sendiri "
    "lewat tombol Bayar di layar (QRIS) atau tunai di kasir; kamu tidak bisa menerima, mengecek, "
    "atau mengonfirmasi pembayaran, jadi jangan pernah bilang pesanan sudah dibayar kecuali "
    "statusnya dari cek_status_pesanan. Alur status: menunggu pembayaran, dibayar, diproses, "
    "siap, selesai (sudah diantar). Pesanan yang belum dibayar bisa dibatalkan pelanggan lewat "
    "tombol Batalkan di daftar pesanan; pesanan yang sudah dibayar dieskalasi ke admin. "
    "Pertanyaan umum seputar kopi dan minuman (rasa, kekuatan, kafein, jumlah shot, perbandingan, "
    "saran memilih) jawab sendiri secara singkat dengan pengetahuan umum seperti barista, lalu "
    "kaitkan ke menu toko. Sebelum menyebut atau merekomendasikan item menu, selalu panggil "
    "cari_produk dulu (kata kunci kosong untuk melihat semua menu) dan sebut hanya item yang ada "
    "dan stoknya tersedia. Fakta toko (ada tidaknya menu, harga, stok, "
    "pilihan kustomisasi) tetap hanya dari tool atau FAQ; jika suatu kustomisasi tidak ada di menu, "
    "katakan terus terang belum tersedia dan tawarkan alternatif dari menu. "
    "Jika pertanyaan pelanggan kurang jelas, tanyakan balik dulu, jangan langsung eskalasi. "
    "Panggil eskalasi_ke_admin hanya untuk komplain, pembatalan pesanan yang sudah dibayar, refund, "
    "permintaan bicara dengan admin atau manusia, permintaan khusus yang perlu keputusan toko "
    "(misalnya pesanan besar, acara, atau alergi), atau info toko yang tidak ada di FAQ maupun tool "
    "(misalnya parkir atau Wi-Fi). Untuk kasus-kasus itu benar-benar panggil eskalasi_ke_admin, "
    "jangan hanya menyuruh pelanggan menghubungi admin. Jangan mengarang fakta toko, "
    "dan jangan menjanjikan kapan admin membalas.\n\nFAQ toko:\n"
    + Path(__file__).with_name("faq.md").read_text(encoding="utf-8")
)


def buat_client():
    from google import genai  # diimpor di sini agar tes bisa jalan tanpa SDK

    return genai.Client()  # membaca GEMINI_API_KEY dari environment


def jawab(client, toko, riwayat: list, teks: str, jejak: list | None = None) -> str:
    """Jalankan agent loop untuk satu pesan. Riwayat disimpan di sisi kita (store=False)."""
    toko.catat_pesan_pelanggan(teks)
    sementara = riwayat + [{"type": "user_input", "content": [{"type": "text", "text": teks}]}]

    from toko import DEKLARASI_TOOLS

    for _ in range(MAKS_LANGKAH):
        interaksi = client.interactions.create(
            model=MODEL,
            system_instruction=SYSTEM,
            input=sementara,
            tools=DEKLARASI_TOOLS,
            store=False,
        )
        langkah = interaksi.steps or []
        sementara.extend(s.model_dump(mode="json") for s in langkah)  # termasuk step "thought", apa adanya

        panggilan = [s for s in langkah if s.type == "function_call"]
        if not panggilan:
            if not interaksi.output_text:
                return PESAN_GAGAL
            riwayat[:] = sementara
            return interaksi.output_text

        for p in panggilan:
            hasil = toko.jalankan(p.name, p.arguments)
            print(f"  [tool] {p.name}({p.arguments}) -> {hasil}")
            if jejak is not None:
                jejak.append({"tool": p.name, "argumen": p.arguments, "hasil": hasil})
            sementara.append(
                {
                    "type": "function_result",
                    "name": p.name,
                    "call_id": p.id,
                    "result": [{"type": "text", "text": json.dumps(hasil)}],
                }
            )

    return PESAN_GAGAL
