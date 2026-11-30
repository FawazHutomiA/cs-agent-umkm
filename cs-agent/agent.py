"""Chat dengan agent di terminal: python agent.py"""

import os
import sys

from toko import Toko


def main() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv()  # baca .env jika ada
    except ImportError:
        pass
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        sys.exit("GEMINI_API_KEY belum diset. Lihat README.md.")
    from llm import buat_client, jawab  # setelah .env dibaca agar GEMINI_MODEL berlaku

    client, toko, riwayat = buat_client(), Toko(), []
    print("Chat dimulai. Gunakan data dummy saja. Ketik 'keluar' untuk berhenti.")
    while True:
        try:
            teks = input("Anda: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if teks.lower() == "keluar":
            break
        if not teks:
            continue
        try:
            print("Bot:", jawab(client, toko, riwayat, teks))
        except Exception as e:  # batas program: tampilkan error API, jangan matikan chat
            print(f"Error: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
