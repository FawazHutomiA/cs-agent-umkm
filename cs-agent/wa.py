"""Protokol WhatsApp Cloud API: verifikasi signature, baca webhook, kirim pesan."""

import hashlib
import hmac
import json
import os
import urllib.error
import urllib.request


def signature_valid(app_secret: str, body: bytes, header: str | None) -> bool:
    """Cek header X-Hub-Signature-256 terhadap body mentah."""
    if not app_secret or not header or not header.startswith("sha256="):
        return False
    harapan = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(harapan.encode(), header[len("sha256=") :].encode())


def baca_pesan(data: dict, phone_number_id: str) -> list[dict]:
    """Ambil pesan masuk untuk nomor kita. Status terkirim/dibaca diabaikan.

    teks bernilai None untuk pesan selain teks. nomor bisa None (pengguna dengan username),
    sehingga pelanggan dikenali lewat from_user_id.
    """
    hasil = []
    for entry in data.get("entry", []):
        for perubahan in entry.get("changes", []):
            nilai = perubahan.get("value", {})
            if nilai.get("metadata", {}).get("phone_number_id") != phone_number_id:
                continue
            for m in nilai.get("messages", []):
                pelanggan = m.get("from_user_id") or m.get("from")
                if not m.get("id") or not pelanggan:
                    continue
                teks = m.get("text", {}).get("body") if m.get("type") == "text" else None
                hasil.append(
                    {"id": m["id"], "pelanggan": pelanggan, "nomor": m.get("from"), "teks": teks}
                )
    return hasil


def isi_kirim(pelanggan: str, nomor: str | None, teks: str) -> dict:
    tujuan = {"to": nomor} if nomor else {"recipient": pelanggan}
    return {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        **tujuan,
        "type": "text",
        "text": {"body": teks[:4096]},
    }


def kirim(pelanggan: str, nomor: str | None, teks: str) -> None:
    versi = os.getenv("GRAPH_VERSION", "v27.0")
    url = f"https://graph.facebook.com/{versi}/{os.environ['WA_PHONE_NUMBER_ID']}/messages"
    permintaan = urllib.request.Request(
        url,
        data=json.dumps(isi_kirim(pelanggan, nomor, teks)).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['WA_ACCESS_TOKEN']}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(permintaan, timeout=15):
            pass
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:500]
        raise RuntimeError(f"WhatsApp API {e.code}: {detail}") from e
