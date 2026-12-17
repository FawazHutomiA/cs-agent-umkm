"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import Gelembung from "@/components/Gelembung";
import JejakTool from "@/components/JejakTool";
import PilihMeja from "@/components/PilihMeja";
import { api } from "@/lib/api";
import type { BalasanChat, HasilPilihMeja, InfoMeja, Jejak, Pesan } from "@/lib/types";

const MAKS_PANJANG = 500; // sama dengan web_chat.MAKS_PANJANG di backend
const CONTOH = ["Menu apa saja yang ada?", "Pesan 2 kopi susu", "Saya di meja 3"];

/** Meja yang dipilih lewat chat, dan apakah pesanan baru dibuat tanpa meja. */
function bacaJejak(jejak: Jejak[]) {
  let meja: number | null = null;
  let pesananTanpaMeja = false;
  for (const j of jejak) {
    if (j.tool === "pilih_meja" && typeof j.hasil.meja === "number") meja = j.hasil.meja;
    if (j.tool === "konfirmasi_pesanan" && j.hasil.status === "pesanan dibuat" && j.hasil.meja == null)
      pesananTanpaMeja = true;
  }
  return { meja, pesananTanpaMeja };
}

export default function Beranda() {
  const [pesan, setPesan] = useState<Pesan[]>([]);
  const [teks, setTeks] = useState("");
  const [sibuk, setSibuk] = useState(false);
  const [meja, setMeja] = useState<number | null>(null);
  const [jumlahMeja, setJumlahMeja] = useState(12);
  const [panelMeja, setPanelMeja] = useState(false);
  const akhir = useRef<HTMLDivElement>(null);
  const kolom = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api<InfoMeja>("/api/meja")
      .then((d) => {
        setMeja(d.meja);
        setJumlahMeja(d.jumlah_meja);
      })
      .catch(() => {}); // meja tetap bisa dipilih; error tampil saat memilih
  }, []);

  useEffect(() => {
    akhir.current?.scrollIntoView({ block: "end" });
  }, [pesan, sibuk, panelMeja]);

  const sistem = (t: string) => setPesan((p) => [...p, { dari: "sistem", teks: t }]);

  async function kirim(isi: string) {
    isi = isi.trim();
    if (!isi || sibuk) return;
    setPesan((p) => [...p, { dari: "saya", teks: isi }]);
    setTeks("");
    setSibuk(true);
    try {
      const data = await api<BalasanChat>("/api/chat", "POST", { teks: isi });
      setPesan((p) => [...p, { dari: "cs", teks: data.balasan, jejak: data.jejak }]);
      const { meja: mejaBaru, pesananTanpaMeja } = bacaJejak(data.jejak);
      if (mejaBaru !== null) setMeja(mejaBaru);
      if (pesananTanpaMeja && mejaBaru === null) setPanelMeja(true);
    } catch (e) {
      sistem(`Gagal: ${(e as Error).message}`);
    } finally {
      setSibuk(false);
      kolom.current?.focus();
    }
  }

  async function pilihMeja(nomor: number) {
    setSibuk(true);
    try {
      const d = await api<HasilPilihMeja>("/api/meja", "POST", { nomor });
      setMeja(d.meja);
      setPanelMeja(false);
      const dipindah = d.pesanan_aktif_dipindah;
      sistem(
        dipindah > 0
          ? `Meja ${d.meja} dipilih. ${dipindah} pesanan aktif akan diantar ke meja ini.`
          : `Meja ${d.meja} dipilih. Pesanan berikutnya diantar ke meja ini.`,
      );
    } catch (e) {
      sistem(`Gagal memilih meja: ${(e as Error).message}`);
    } finally {
      setSibuk(false);
    }
  }

  async function chatBaru() {
    await api("/api/reset", "POST").catch(() => {}); // sesi lama tetap tidak dipakai lagi di layar
    setPesan([]);
    setMeja(null);
    setPanelMeja(false);
    kolom.current?.focus();
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    kirim(teks);
  }

  return (
    <main className="mx-auto flex h-dvh max-w-2xl flex-col gap-3 p-4">
      <header className="flex items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <span aria-hidden className="grid size-10 shrink-0 place-items-center rounded-xl bg-aksen text-xl text-di-aksen">
            ☕
          </span>
          <h1 className="truncate text-lg font-semibold">Kopi Kita · CS Agent</h1>
        </div>
        <div className="flex shrink-0 gap-2">
          <button
            type="button"
            onClick={() => setPanelMeja((b) => !b)}
            disabled={sibuk}
            aria-expanded={panelMeja}
            className={`rounded-xl px-3 py-2 text-sm font-medium disabled:opacity-50 ${
              meja ? "bg-aksen text-di-aksen hover:bg-aksen-tua" : "border border-aksen text-aksen hover:bg-kartu"
            }`}
          >
            {meja ? `Meja ${meja}` : "Pilih meja"}
          </button>
          <button
            type="button"
            onClick={chatBaru}
            disabled={sibuk}
            className="rounded-xl border border-garis px-3 py-2 text-sm hover:bg-kartu disabled:opacity-50"
          >
            Chat baru
          </button>
        </div>
      </header>

      <p className="text-sm text-redup">
        Demo portofolio. Jangan masukkan data pribadi: isi chat diproses Gemini API dan dapat ditinjau.
        Untuk usia 18 tahun ke atas.
      </p>

      {panelMeja && (
        <PilihMeja
          jumlah={jumlahMeja}
          terpilih={meja}
          sibuk={sibuk}
          onPilih={pilihMeja}
          onTutup={() => setPanelMeja(false)}
        />
      )}

      <div className="flex flex-1 flex-col gap-2 overflow-y-auto" aria-live="polite">
        {pesan.length === 0 && !panelMeja && (
          <div className="m-auto flex flex-col items-center gap-3 text-center text-redup">
            <p>
              {meja
                ? `Anda di meja ${meja}. Tanya menu atau langsung pesan.`
                : "Pilih nomor meja dulu, atau langsung pesan dan pilih meja nanti."}
            </p>
            {!meja && (
              <button
                type="button"
                onClick={() => setPanelMeja(true)}
                className="rounded-xl bg-aksen px-4 py-2 font-medium text-di-aksen hover:bg-aksen-tua"
              >
                Pilih nomor meja
              </button>
            )}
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
          placeholder="Contoh: pesan 1 americano"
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
