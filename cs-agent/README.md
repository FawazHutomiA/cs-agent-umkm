# CS Agent UMKM

Agent WhatsApp dan terminal: cek harga dan stok, buat draf pesanan, simpan setelah pelanggan setuju.

## Persiapan (PowerShell, di folder ini)

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
```

```powershell
Copy-Item .env.example .env
```

Jalankan `Copy-Item` sekali saja agar `.env` yang sudah terisi tidak tertimpa. Isi `.env` di editor.

## Chat di terminal

Isi `GEMINI_API_KEY` di `.env`, lalu:

```powershell
.\.venv\Scripts\python agent.py
```

## Tools, FAQ, dan admin

Tools: `cek_produk`, `cari_produk`, `siapkan_pesanan`, `konfirmasi_pesanan`, `cek_status_pesanan`,
`eskalasi_ke_admin`. FAQ diedit di `faq.md` (mulai ulang server sesudahnya).

Eskalasi hanya dicatat di database. Belum ada notifikasi, dan bot tetap membalas.

```powershell
.\.venv\Scripts\python admin.py web.db
```

```powershell
.\.venv\Scripts\python admin.py web.db status 1 siap
```

```powershell
.\.venv\Scripts\python admin.py web.db tutup 1
```

Untuk data WhatsApp ganti `web.db` dengan `toko.db`.

## Web chat

Cukup `GEMINI_API_KEY` di `.env`:

```powershell
.\.venv\Scripts\python -m uvicorn web:app --env-file .env --port 8001
```

Buka http://localhost:8001. Untuk dibagikan sementara:

```powershell
cloudflared tunnel --url http://localhost:8001
```

Batas: 500 karakter per pesan, 20 pesan per jam per sesi, 200 pesan per hari untuk semua pengunjung.
Data web chat disimpan di `web.db`, terpisah dari WhatsApp. Stok dipakai bersama oleh semua pengunjung.
Kode: `web.py` (server), `web_chat.py` (logika), `web.html` (tampilan).

## Deploy web chat ke Vercel dengan PostgreSQL (Neon)

1. Push repository ke GitHub. `.env` tidak boleh ikut.
2. Di Vercel impor repository, lalu set **Root Directory** ke `cs-agent`.
3. Tambahkan environment variable `GEMINI_API_KEY`.
4. Di tab Storage tambahkan Neon (paket Free) dan hubungkan ke project. Ini mengisi `DATABASE_URL`.
5. Deploy ulang.

Entry point diatur di `pyproject.toml` (`web:app`). Hanya web chat yang di-deploy.
Paket Hobby Vercel ditujukan untuk pemakaian non-komersial; cek ketentuannya.

Admin untuk database Neon: set `$env:CS_DATABASE_URL`, lalu
`.\.venv\Scripts\python admin.py postgres`.

Tes terhadap PostgreSQL asli: set `$env:CS_TEST_DATABASE_URL` (koneksi unpooled), lalu
`.\.venv\Scripts\python -m unittest test_postgres -v`.

## Alternatif: Render (paket free)

1. Push repository (root: folder cs-agent-umkm, berisi render.yaml) ke GitHub. `.env` tidak boleh ikut.
2. Di https://dashboard.render.com pilih New > Blueprint, hubungkan repository.
3. Isi `GEMINI_API_KEY` saat diminta, lalu deploy.

Batasan paket free (https://render.com/docs/free): tidur setelah 15 menit tanpa trafik dan butuh
sekitar 1 menit untuk bangun; data SQLite (stok, pesanan, riwayat, hitungan kuota) hilang saat
redeploy, restart, atau tidur; tidak ada shell, jadi `admin.py` tidak bisa dipakai di sana.
Hanya web chat yang di-deploy, bukan webhook WhatsApp.

## WhatsApp

1. Di https://developers.facebook.com buat app dengan use case WhatsApp. Ikuti
   https://developers.facebook.com/documentation/business-messaging/whatsapp/get-started
2. Isi `.env`: `WA_ACCESS_TOKEN` dan `WA_PHONE_NUMBER_ID` (halaman API Setup),
   `WA_APP_SECRET` (App settings > Basic), `WA_VERIFY_TOKEN` (karang sendiri, panjang dan acak).
3. Tambahkan nomor HP Anda sebagai penerima nomor test.
4. Jalankan server (satu worker saja):

```powershell
.\.venv\Scripts\python -m uvicorn app:app --env-file .env --port 8000
```

5. Di terminal kedua, buka tunnel (instal `cloudflared` dulu):

```powershell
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

## Tes (tanpa API key)

```powershell
python -m unittest -v
```

## Struktur

| File | Isi |
|---|---|
| `app.py` | Endpoint webhook dan worker |
| `wa.py` | Signature, baca payload, kirim pesan |
| `antrian.py` | Antrian, anti duplikat, batas pesan |
| `llm.py` | Agent loop dan panggilan Gemini (model `gemini-3.5-flash-lite`) |
| `toko.py` | Aturan pesanan dan tools |
| `db.py` | Koneksi SQLite atau PostgreSQL, skema, produk contoh |
| `agent.py` | Chat terminal |

## Batasan

- Satu worker, pesan diproses bergantian. Cukup untuk demo.
- Pesan yang gagal atau terpotong tidak diulang otomatis.
- Pesan di atas 30 per jam per pelanggan diabaikan tanpa balasan.
- Belum ada notifikasi eskalasi, halaman admin, atau batas biaya harian untuk WhatsApp.
- Chat terminal tidak menyimpan data (database di memori).
- Deteksi persetujuan memakai daftar kata sederhana.
- Free tier Gemini: isi chat dapat dipakai Google dan ditinjau manusia. Pakai data dummy.
  Untuk pelanggan asli aktifkan billing. Baca https://ai.google.dev/gemini-api/terms
