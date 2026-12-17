# CS Agent UMKM

CS agent untuk kedai kopi fiktif **Kopi Kita**: cek harga dan stok, buat draf pesanan, simpan
setelah pelanggan setuju, bayar (simulasi QRIS atau tunai), pantau status sampai diantar ke meja,
cetak struk, dan eskalasi ke admin. Ada halaman staf untuk kasir dan barista. Bisa dipakai lewat
web chat, WhatsApp, atau terminal. Proyek portofolio; seluruh data dan pembayaran simulasi.

**Demo:** https://cs-agent-umkm-web.vercel.app (API: https://cs-agent-umkm.vercel.app/api/health)

## Struktur

| Folder | Isi |
|---|---|
| `api/` | Backend Python: FastAPI, agent loop Gemini, tools toko, database, webhook WhatsApp |
| `web/` | Frontend Next.js 16 + Tailwind 4 untuk web chat |

Browser hanya bicara ke Next.js. Permintaan `/api/*` diteruskan ke FastAPI (`API_URL`), jadi
cookie sesi tetap satu origin.

| File | Isi |
|---|---|
| `api/main.py` | Endpoint HTTP: chat, menu, meja, pesanan, pembayaran, struk, dan `/api/staf/*` |
| `api/kasir.py` | Pembayaran simulasi, struk, alur status, mode demo, login staf |
| `api/web_chat.py` | Sesi, batas pemakaian, panggilan agent |
| `api/llm.py` | Agent loop dan panggilan Gemini (model `gemini-3.5-flash-lite`) |
| `api/toko.py` | Aturan pesanan dan tools |
| `api/db.py` | Koneksi SQLite atau PostgreSQL, skema, 14 menu awal |
| `api/faq.md` | FAQ toko (mulai ulang server sesudah diedit) |
| `api/webhook.py` | Server webhook WhatsApp dan worker |
| `api/wa.py`, `api/antrian.py` | Signature dan pesan WhatsApp; antrian, anti duplikat, batas pesan |
| `api/agent.py` | Chat terminal |
| `api/admin.py` | Admin terminal: eskalasi dan status pesanan |
| `web/app/page.tsx` | Halaman pelanggan: menu, chat, pesanan |
| `web/app/staf/page.tsx` | Halaman staf (kasir dan barista) |
| `web/components/` | Menu bergambar (`DaftarMenu`, `KartuMenu`, `DetailMenu`, `GambarMenu`), chat, pemilih meja, `PesananSaya`, `Pembayaran`, `Struk` |
| `web/lib/visual-menu.ts` | Cara menggambar tiap menu dan warna kategori |
| `web/lib/api.ts` | Pemanggil API |

## Menjalankan di lokal

Backend (sekali saja):

```bash
cd api && python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt && cp -n .env.example .env
```

Isi `GEMINI_API_KEY`, `DATABASE_URL` (connection string Neon, sama dengan di Vercel), dan
`STAFF_PASSWORD` (untuk halaman staf) di `api/.env` lewat editor. Untuk web chat, variabel WhatsApp
boleh kosong.

Frontend (sekali saja):

```bash
cd web && pnpm install
```

Jalankan keduanya sekaligus (API di port 8001, web di port 3001):

```bash
cd web && pnpm dev
```

Buka http://localhost:3001. Atau jalankan terpisah: `cd api && .venv/bin/python -m uvicorn main:app --env-file .env --port 8001`
dan `cd web && pnpm dev:web`.

Windows (PowerShell): ganti `.venv/bin/python` dengan `.\.venv\Scripts\python` dan `cp -n` dengan
`Copy-Item .env.example .env` (sekali saja, agar `.env` yang sudah terisi tidak tertimpa).

Batas: 500 karakter per pesan, 20 pesan per jam per sesi, 200 pesan per hari untuk semua pengunjung.
Data web chat disimpan di database `DATABASE_URL`, jadi lokal dan produksi memakai data yang sama: pesanan
dan stok dari laptop langsung terlihat di demo online. Jika `DATABASE_URL` kosong, dipakai SQLite `api/web.db`.
WhatsApp memakai SQLite sendiri (`toko.db`). Stok dipakai bersama oleh semua pengunjung.

## Chat di terminal

```bash
cd api && .venv/bin/python agent.py
```

Chat terminal tidak menyimpan data (database di memori).

## Tools, FAQ, dan admin

Tools: `cek_produk`, `cari_produk`, `siapkan_pesanan`, `konfirmasi_pesanan`, `cek_status_pesanan`,
`pilih_meja`, `eskalasi_ke_admin`. Agent hanya membuat draf; pesanan disimpan setelah pelanggan membalas setuju.

### Menu

14 menu dalam tiga kategori (kopi, non-kopi, makanan), diisi otomatis dari `PRODUK_AWAL` di `api/db.py`.
Menu baru ditambahkan ke database yang sudah ada; harga dan stok menu lama tidak ditimpa.

Di web, menu tampil sebagai kartu bergambar di samping chat (tab "Menu" di HP). Gambarnya ilustrasi
SVG buatan sendiri, bukan foto: uap naik dari minuman panas, es mengapung di minuman dingin, kartu
miring mengikuti kursor, dan gambar membesar saat disorot. Klik kartu untuk melihat deskripsi, stok,
dan memilih jumlah. Tombol "Pesan" mengirim pesan ke agent, jadi pesanan tetap lewat draf dan
konfirmasi "ya" seperti biasa. Menu baru tanpa ilustrasi khusus memakai gambar cangkir bawaan.

### Nomor meja

Pesanan diantar ke meja 1 sampai 12 (`JUMLAH_MEJA` di `api/toko.py`). Meja bisa dipilih kapan saja:

- **Sebelum memesan:** tombol "Pilih meja" di web (langsung ke `POST /api/meja`, tanpa memakai kuota
  Gemini), atau sebut di chat ("saya di meja 3") sehingga agent memanggil `pilih_meja`.
- **Sesudah memesan:** pesanan tetap tersimpan tanpa meja. Agent lalu meminta nomor meja, dan web
  membuka pemilih meja otomatis. Begitu dipilih, semua pesanan aktif (diterima, diproses, siap) ikut
  memakai meja itu. Pindah meja juga memindahkan pesanan aktif.

Nanti tiap meja bisa diberi QR yang langsung mengisi nomornya; untuk sekarang nomor dipilih manual.

### Pembayaran dan status pesanan

```
menunggu pembayaran → dibayar → diproses → siap → selesai (sudah diantar)
```

1. Pesanan yang dikonfirmasi berstatus **menunggu pembayaran**. Tagihan dan tombol **Bayar** muncul
   di bawah chat dan di tab **Pesanan**. Semua pesanan yang belum dibayar dibayar sekaligus; meja
   wajib dipilih dulu.
2. **QRIS (simulasi):** layar menampilkan QR dan tombol "Simulasikan pembayaran berhasil". QR-nya
   bukan QRIS sungguhan dan tidak bisa dibayar dengan aplikasi bank. Untuk toko sungguhan, tombol ini
   diganti callback dari penyedia pembayaran.
3. **Tunai:** pelanggan mendapat kode `PAY-XXXXXX` untuk ditunjukkan ke kasir. Kasir menekan
   "Terima tunai" di halaman staf, dan layar pelanggan berubah sendiri.
4. Setelah lunas, **struk** bisa dibuka dan dicetak dari tab Pesanan. Status diperbarui setiap 4 detik.
5. Pesanan yang belum dibayar bisa dibatalkan pelanggan; stok dikembalikan. Pesanan yang sudah
   dibayar hanya bisa dibatalkan staf, dan pengembalian uang diurus manual.

Agent tidak bisa menerima atau mengonfirmasi pembayaran; ia hanya mengarahkan ke tombol Bayar atau kasir.

**Mode demo** (`DEMO_OTOMATIS=1`, bawaan): pesanan yang sudah dibayar maju sendiri (dibayar → diproses
setelah 10 detik, → siap dan → selesai masing-masing setelah 40 detik), dan pembayaran tunai juga bisa
disimulasikan dari layar pelanggan. Agar hanya staf yang mengubah status, isi `DEMO_OTOMATIS=0`.

### Halaman staf

Buka `/staf` (misalnya http://localhost:3001/staf) dan masuk dengan `STAFF_PASSWORD`. Isinya: pembayaran
tunai yang menunggu, papan pesanan per status dengan tombol maju satu langkah atau batalkan,
pembayaran lunas terakhir beserta struknya, dan eskalasi terbuka. Jika `STAFF_PASSWORD` kosong, login
staf dimatikan. Login dikunci sementara setelah 10 kali salah dalam 15 menit; sesi berlaku 12 jam.

### Admin terminal

Eskalasi hanya dicatat di database. Belum ada notifikasi, dan bot tetap membalas. Eskalasi juga bisa
ditutup dari halaman staf.

```bash
cd api && .venv/bin/python admin.py
```

```bash
cd api && .venv/bin/python admin.py status 1 siap
```

```bash
cd api && .venv/bin/python admin.py tutup 1
```

`admin.py` membaca `DATABASE_URL` dari `api/.env`, jadi perintah di atas mengubah data produksi.
`admin.py status` mengubah status apa saja tanpa aturan alur dan tanpa mengembalikan stok; untuk
pekerjaan sehari-hari pakai halaman staf.
Untuk data WhatsApp jalankan dengan `DATABASE_URL= WEB_DB_PATH=toko.db`.

## Tes (tanpa API key)

```bash
cd api && .venv/bin/python -m unittest -v
```

Tes tidak membaca `api/.env` dan memakai SQLite sementara, jadi aman dijalankan walaupun `DATABASE_URL`
berisi database produksi. Tes PostgreSQL asli dilewati kecuali `CS_TEST_DATABASE_URL` (koneksi unpooled,
sebaiknya database terpisah) diisi.

## Deploy ke Vercel (dua project dari satu repository)

Backend dan frontend adalah dua project Vercel. Urutannya penting karena frontend butuh alamat backend.

1. **Backend.** Import repository, set **Root Directory** `api`, isi `GEMINI_API_KEY` dan
   `STAFF_PASSWORD` (opsional `DEMO_OTOMATIS=0`). Di tab Storage
   tambahkan Neon (paket Free) dan hubungkan ke project; ini mengisi `DATABASE_URL`. Entry point
   diatur di `api/pyproject.toml` (`main:app`). Setelah deploy, `GET /api/health` harus membalas
   `{"ok": true}`.
2. **Frontend.** Import repository yang sama sebagai project kedua, set **Root Directory** `web`, dan
   isi `API_URL` dengan alamat produksi backend (tanpa garis miring di akhir). Deploy.

Hanya web chat yang di-deploy, bukan webhook WhatsApp. Paket Hobby Vercel ditujukan untuk pemakaian
non-komersial.

## WhatsApp

1. Di https://developers.facebook.com buat app dengan use case WhatsApp. Ikuti
   https://developers.facebook.com/documentation/business-messaging/whatsapp/get-started
2. Isi `api/.env`: `WA_ACCESS_TOKEN` dan `WA_PHONE_NUMBER_ID` (halaman API Setup),
   `WA_APP_SECRET` (App settings > Basic), `WA_VERIFY_TOKEN` (karang sendiri, panjang dan acak).
3. Tambahkan nomor HP Anda sebagai penerima nomor test.
4. Jalankan server (satu worker saja):

```bash
cd api && .venv/bin/python -m uvicorn webhook:app --env-file .env --port 8000
```

5. Di terminal kedua, buka tunnel (instal `cloudflared` dulu):

```bash
cloudflared tunnel --url http://localhost:8000
```

6. Di dashboard Meta, bagian webhook WhatsApp: Callback URL `https://ALAMAT-TUNNEL/webhook`,
   isi Verify token yang sama, lalu subscribe field `messages`.
7. Kirim chat dari HP ke nomor test.

Alamat tunnel gratis berubah setiap dijalankan ulang, jadi Callback URL harus diperbarui.

### Jika tidak ada balasan

| Gejala | Cek |
|---|---|
| Verifikasi webhook gagal | Server dan tunnel hidup, Verify token sama |
| Tidak ada `POST /webhook` di log | Field `messages` sudah disubscribe, app mode (sebagian webhook butuh mode Live) |
| `POST /webhook` 401 | `WA_APP_SECRET` salah |
| 200 tapi tidak ada balasan | `WA_PHONE_NUMBER_ID`, dan error di log |
| `WhatsApp API 401` | Access token kedaluwarsa. Token sementara cepat habis |

## Batasan

- Satu worker, pesan diproses bergantian. Cukup untuk demo.
- Pesan yang gagal atau terpotong tidak diulang otomatis.
- Pesan di atas 30 per jam per pelanggan WhatsApp diabaikan tanpa balasan.
- Pembayaran hanya simulasi; belum terhubung ke penyedia QRIS.
- Satu password untuk semua staf, tanpa akun per orang.
- Belum ada notifikasi eskalasi atau batas biaya harian untuk WhatsApp.
- Deteksi persetujuan memakai daftar kata sederhana.
- Free tier Gemini: isi chat dapat dipakai Google dan ditinjau manusia. Pakai data dummy.
  Untuk pelanggan asli aktifkan billing. Baca https://ai.google.dev/gemini-api/terms
