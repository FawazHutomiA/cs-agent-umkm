"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import Gelembung from "@/components/Gelembung";
import JejakTool from "@/components/JejakTool";
import { api } from "@/lib/api";
import type { BalasanChat, Pesan } from "@/lib/types";

const MAKS_PANJANG = 500; // sama dengan web_chat.MAKS_PANJANG di backend
const CONTOH = ["Harga kopi susu berapa?", "Menu apa saja yang ada?", "Pesan 2 americano"];

export default function Beranda() {
  const [pesan, setPesan] = useState<Pesan[]>([]);
  const [teks, setTeks] = useState("");
  const [sibuk, setSibuk] = useState(false);
  const akhir = useRef<HTMLDivElement>(null);
  const kolom = useRef<HTMLInputElement>(null);

  useEffect(() => {
    akhir.current?.scrollIntoView({ block: "end" });
  }, [pesan, sibuk]);

  async function kirim(isi: string) {
    isi = isi.trim();
    if (!isi || sibuk) return;
    setPesan((p) => [...p, { dari: "saya", teks: isi }]);
    setTeks("");
    setSibuk(true);
    try {
      const data = await api<BalasanChat>("/api/chat", "POST", { teks: isi });
      setPesan((p) => [...p, { dari: "cs", teks: data.balasan, jejak: data.jejak }]);
    } catch (e) {
      setPesan((p) => [...p, { dari: "sistem", teks: `Gagal: ${(e as Error).message}` }]);
    } finally {
      setSibuk(false);
      kolom.current?.focus();
    }
  }

  async function chatBaru() {
    await api("/api/reset", "POST").catch(() => {}); // sesi lama tetap tidak dipakai lagi di layar
    setPesan([]);
    kolom.current?.focus();
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    kirim(teks);
  }

  return (
    <main className="mx-auto flex h-dvh max-w-2xl flex-col gap-3 p-4">
      <header className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span aria-hidden className="grid size-10 place-items-center rounded-xl bg-aksen text-xl text-di-aksen">
            ☕
          </span>
          <h1 className="text-lg font-semibold">Kopi Kita · CS Agent</h1>
        </div>
        <button
          type="button"
          onClick={chatBaru}
          disabled={sibuk}
          className="rounded-xl border border-garis px-4 py-2 text-sm hover:bg-kartu disabled:opacity-50"
        >
          Chat baru
        </button>
      </header>

      <p className="text-sm text-redup">
        Demo portofolio. Jangan masukkan data pribadi: isi chat diproses Gemini API dan dapat ditinjau.
        Untuk usia 18 tahun ke atas.
      </p>

      <div className="flex flex-1 flex-col gap-2 overflow-y-auto" aria-live="polite">
        {pesan.length === 0 && (
          <div className="m-auto flex flex-col items-center gap-3 text-center text-redup">
            <p>Tanya menu, harga, stok, atau pesan langsung di sini.</p>
            <div className="flex flex-wrap justify-center gap-2">
              {CONTOH.map((c) => (
                <button
                  key={c}
                  type="button"
                  onClick={() => kirim(c)}
                  className="rounded-full border border-garis bg-kartu px-3 py-1.5 text-sm text-teks hover:border-aksen"
                >
                  {c}
                </button>
              ))}
            </div>
          </div>
        )}
        {pesan.map((p, i) => (
          <div key={i} className="flex flex-col gap-1">
            {p.dari === "cs" && <JejakTool jejak={p.jejak} />}
            <Gelembung pesan={p} />
          </div>
        ))}
        {sibuk && <Gelembung pesan={{ dari: "sistem", teks: "Mengetik…" }} />}
        <div ref={akhir} />
      </div>

      <form onSubmit={onSubmit} className="flex gap-2">
        <input
          ref={kolom}
          value={teks}
          onChange={(e) => setTeks(e.target.value)}
          maxLength={MAKS_PANJANG}
          placeholder="Contoh: harga kopi susu berapa?"
          autoComplete="off"
          aria-label="Pesan"
          className="min-w-0 flex-1 rounded-xl border border-redup/50 bg-kartu px-3 py-2.5 outline-none focus:border-aksen"
        />
        <button
          disabled={sibuk || !teks.trim()}
          className="rounded-xl bg-aksen px-4 py-2.5 font-medium text-di-aksen hover:bg-aksen-tua disabled:opacity-50"
        >
          Kirim
        </button>
      </form>
    </main>
  );
}
