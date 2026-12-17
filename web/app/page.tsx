"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import DaftarMenu from "@/components/DaftarMenu";
import DetailMenu from "@/components/DetailMenu";
import Gelembung from "@/components/Gelembung";
import JejakTool from "@/components/JejakTool";
import { useKonfirmasi } from "@/components/Konfirmasi";
import Pembayaran from "@/components/Pembayaran";
import PesananSaya from "@/components/PesananSaya";
import PilihMeja from "@/components/PilihMeja";
import Struk from "@/components/Struk";
import { api } from "@/lib/api";
import { AKTIF } from "@/lib/status";
import type { BalasanChat, HasilPilihMeja, InfoMeja, InfoPesanan, Jejak, Pesan, Produk } from "@/lib/types";
import { judul, rupiah } from "@/lib/visual-menu";

const MAKS_PANJANG = 500; // sama dengan web_chat.MAKS_PANJANG di backend
const CONTOH = ["Rekomendasi kopi yang tidak pahit?", "Ada makanan apa?", "Saya di meja 3"];

/** Meja yang dipilih lewat chat, apakah pesanan baru dibuat tanpa meja, dan apakah stok berubah. */
function bacaJejak(jejak: Jejak[]) {
  let meja: number | null = null;
  let pesananTanpaMeja = false;
  let pesananDibuat = false;
  for (const j of jejak) {
    if (j.tool === "pilih_meja" && typeof j.hasil.meja === "number") meja = j.hasil.meja;
    if (j.tool === "konfirmasi_pesanan" && j.hasil.status === "pesanan dibuat") {
      pesananDibuat = true;
      if (j.hasil.meja == null) pesananTanpaMeja = true;
    }
  }
  return { meja, pesananTanpaMeja, pesananDibuat };
}

export default function Beranda() {
  const [pesan, setPesan] = useState<Pesan[]>([]);
  const [teks, setTeks] = useState("");
  const [sibuk, setSibuk] = useState(false);
  const [meja, setMeja] = useState<number | null>(null);
  const [jumlahMeja, setJumlahMeja] = useState(12);
  const [panelMeja, setPanelMeja] = useState(false);
  const [menu, setMenu] = useState<Produk[] | null>(null);
  const [menuGagal, setMenuGagal] = useState(false);
  const [detail, setDetail] = useState<Produk | null>(null);
  // Di HP ketiganya tab; di desktop menu selalu tampil dan kolom kanan memilih chat atau pesanan.
  const [tab, setTab] = useState<"menu" | "chat" | "pesanan">("menu");
  const [info, setInfo] = useState<InfoPesanan | null>(null);
  const [bayarBuka, setBayarBuka] = useState(false);
  const [strukKode, setStrukKode] = useState<string | null>(null);
  const [dialogKonfirmasi, tanya] = useKonfirmasi();
  const akhir = useRef<HTMLDivElement>(null);
  const kolom = useRef<HTMLInputElement>(null);

  const muatMenu = useCallback(() => {
    api<{ produk: Produk[] }>("/api/menu")
      .then((d) => {
        setMenu(d.produk);
        setMenuGagal(false);
      })
      .catch(() => setMenuGagal(true));
  }, []);

  const muatPesanan = useCallback(() => {
    api<InfoPesanan>("/api/pesanan")
      .then(setInfo)
      .catch(() => {}); // dicoba lagi pada pembaruan berikutnya
  }, []);

  // Perbarui status berkala selama ada pesanan yang masih berjalan atau pembayaran yang ditunggu.
  const berjalan =
    !!info?.pembayaran || !!info?.pesanan.some((p) => AKTIF.has(p.status) && p.status !== "menunggu pembayaran");
  useEffect(() => {
    if (!berjalan && !bayarBuka) return;
    const t = setInterval(muatPesanan, 4000);
    return () => clearInterval(t);
  }, [berjalan, bayarBuka, muatPesanan]);

  useEffect(() => {
    muatPesanan();
    muatMenu();
    api<InfoMeja>("/api/meja")
      .then((d) => {
        setMeja(d.meja);
        setJumlahMeja(d.jumlah_meja);
      })
      .catch(() => {}); // meja tetap bisa dipilih; error tampil saat memilih
  }, [muatMenu, muatPesanan]);

  useEffect(() => {
    akhir.current?.scrollIntoView({ block: "end" });
  }, [pesan, sibuk, panelMeja]);

  const sistem = (t: string) => setPesan((p) => [...p, { dari: "sistem", teks: t }]);

  async function kirim(isi: string) {
    isi = isi.trim();
    if (!isi || sibuk) return;
    setTab("chat");
    setPesan((p) => [...p, { dari: "saya", teks: isi }]);
    setTeks("");
    setSibuk(true);
    try {
      const data = await api<BalasanChat>("/api/chat", "POST", { teks: isi });
      setPesan((p) => [...p, { dari: "cs", teks: data.balasan, jejak: data.jejak }]);
      const { meja: mejaBaru, pesananTanpaMeja, pesananDibuat } = bacaJejak(data.jejak);
      if (mejaBaru !== null) setMeja(mejaBaru);
      if (pesananTanpaMeja && mejaBaru === null) setPanelMeja(true);
      if (pesananDibuat) muatMenu(); // stok berkurang
      if (data.jejak.length) muatPesanan();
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
      muatPesanan();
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
    await api("/api/reset", "POST").catch(() => {}); // pesanan, meja, dan struk tetap tersimpan
    setPesan([]);
    setPanelMeja(false);
    setTab("chat");
    kolom.current?.focus();
  }

  async function batal(id: string) {
    const p = info?.pesanan.find((x) => x.id === id);
    const yakin = await tanya({
      judul: "Batalkan pesanan ini?",
      pesan: "Pesanan yang dibatalkan tidak bisa dikembalikan. Kamu bisa memesan lagi kapan saja.",
      rincian: p && (
        <div className="flex justify-between gap-3">
          <span>
            {p.jumlah} × {judul(p.nama)}
            <span className="block text-xs text-redup">{p.id}</span>
          </span>
          <span className="font-semibold">{rupiah(p.total)}</span>
        </div>
      ),
      ya: "Ya, batalkan",
      tidak: "Tidak jadi",
      bahaya: true,
    });
    if (!yakin) return;
    setSibuk(true);
    try {
      await api(`/api/pesanan/${parseInt(id.replace("ORD-", ""), 10)}/batal`, "POST");
      sistem(`Pesanan ${id} dibatalkan.`);
    } catch (e) {
      sistem(`Gagal membatalkan: ${(e as Error).message}`);
    } finally {
      setSibuk(false);
      muatPesanan();
      muatMenu(); // stok dikembalikan
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    kirim(teks);
  }

  const tabKelas = (aktif: boolean) =>
    `flex-1 rounded-lg py-1.5 text-sm font-medium ${aktif ? "bg-kartu shadow-sm" : "text-redup"}`;
  const kanan = tab === "pesanan" ? "pesanan" : "chat";
  const jumlahAktif = info?.pesanan.filter((p) => AKTIF.has(p.status)).length ?? 0;
  const labelPesanan = `Pesanan${jumlahAktif ? ` (${jumlahAktif})` : ""}`;
  const tagihan = info?.tagihan.jumlah ? info.tagihan : null;

  return (
    <main className="mx-auto flex h-dvh max-w-6xl flex-col gap-3 p-4">
      <header className="flex items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <span aria-hidden className="grid size-10 shrink-0 place-items-center rounded-xl bg-aksen text-xl text-di-aksen">
            ☕
          </span>
          <h1 className="truncate text-lg font-semibold">Kopi Kita</h1>
        </div>
        <div className="flex shrink-0 gap-2">
          <button
            type="button"
            onClick={() => {
              setPanelMeja((b) => !b);
              setTab("chat");
            }}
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

      <div className="flex gap-1 rounded-xl bg-garis/60 p-1 lg:hidden" role="tablist">
        <button role="tab" aria-selected={tab === "menu"} onClick={() => setTab("menu")} className={tabKelas(tab === "menu")}>
          Menu
        </button>
        <button role="tab" aria-selected={tab === "chat"} onClick={() => setTab("chat")} className={tabKelas(tab === "chat")}>
          Chat
        </button>
        <button role="tab" aria-selected={tab === "pesanan"} onClick={() => setTab("pesanan")} className={tabKelas(tab === "pesanan")}>
          {labelPesanan}
        </button>
      </div>

      <div className="grid min-h-0 flex-1 gap-5 lg:grid-cols-[1fr_400px]">
        <div className={`${tab === "menu" ? "flex" : "hidden"} min-h-0 flex-col lg:flex`}>
          <DaftarMenu produk={menu} gagal={menuGagal} onBuka={setDetail} />
        </div>

        <div className={`${tab !== "menu" ? "flex" : "hidden"} min-h-0 flex-col gap-3 lg:flex lg:border-l lg:border-garis lg:pl-5`}>
          <div className="hidden gap-1 rounded-xl bg-garis/60 p-1 lg:flex" role="tablist">
            <button role="tab" aria-selected={kanan === "chat"} onClick={() => setTab("chat")} className={tabKelas(kanan === "chat")}>
              Chat
            </button>
            <button role="tab" aria-selected={kanan === "pesanan"} onClick={() => setTab("pesanan")} className={tabKelas(kanan === "pesanan")}>
              {labelPesanan}
            </button>
          </div>

          {panelMeja && (
            <PilihMeja
              jumlah={jumlahMeja}
              terpilih={meja}
              sibuk={sibuk}
              onPilih={pilihMeja}
              onTutup={() => setPanelMeja(false)}
            />
          )}

          {kanan === "pesanan" && (
            <div className="flex min-h-0 flex-1 flex-col overflow-y-auto">
              {info ? (
                <PesananSaya
                  info={info}
                  sibuk={sibuk}
                  onBayar={() => setBayarBuka(true)}
                  onBatal={batal}
                  onStruk={setStrukKode}
                />
              ) : (
                <p className="m-auto text-sm text-redup">Memuat pesanan…</p>
              )}
            </div>
          )}

          <div className={`${kanan === "chat" ? "flex" : "hidden"} flex-1 flex-col gap-2 overflow-y-auto`} aria-live="polite">
            {pesan.length === 0 && !panelMeja && (
              <div className="m-auto flex flex-col items-center gap-3 text-center text-redup">
                <p>
                  {meja
                    ? `Anda di meja ${meja}. Pilih menu atau tanya di sini.`
                    : "Pilih menu di samping, atau tanya CS di sini. Nomor meja bisa dipilih sebelum atau sesudah pesan."}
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

          {tagihan && kanan === "chat" && (
            <div className="flex items-center justify-between gap-3 rounded-xl border border-aksen/50 bg-kartu px-3 py-2">
              <span className="text-sm">
                Tagihan <strong>{rupiah(tagihan.total)}</strong>
                <span className="text-redup"> · {tagihan.jumlah} pesanan</span>
              </span>
              <button
                type="button"
                onClick={() => setBayarBuka(true)}
                disabled={sibuk}
                className="rounded-lg bg-aksen px-3 py-1.5 text-sm font-semibold text-di-aksen hover:bg-aksen-tua disabled:opacity-50"
              >
                Bayar
              </button>
            </div>
          )}

          <form onSubmit={onSubmit} className={`${kanan === "chat" ? "flex" : "hidden"} gap-2`}>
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
        </div>
      </div>

      {bayarBuka && info && (
        <Pembayaran
          info={info}
          meja={meja}
          onTutup={() => {
            setBayarBuka(false);
            muatPesanan();
          }}
          onPilihMeja={() => {
            setTab("chat");
            setPanelMeja(true);
          }}
          onBerubah={muatPesanan}
          onStruk={(kode) => {
            setTab("pesanan");
            setStrukKode(kode);
          }}
        />
      )}

      {dialogKonfirmasi}

      {strukKode && <Struk url={`/api/struk/${strukKode}`} onTutup={() => setStrukKode(null)} />}

      {detail && (
        <DetailMenu
          produk={detail}
          sibuk={sibuk}
          onTutup={() => setDetail(null)}
          onPesan={(jumlah) => kirim(`Pesan ${jumlah} ${judul(detail.nama)}`)}
        />
      )}
    </main>
  );
}
