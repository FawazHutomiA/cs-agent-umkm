"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { useKonfirmasi } from "@/components/Konfirmasi";
import Struk from "@/components/Struk";
import { ApiError, api } from "@/lib/api";
import { waktuWIB } from "@/lib/status";
import { judul, rupiah } from "@/lib/visual-menu";

type PesananStaf = {
  id: string;
  nomor: number;
  nama: string;
  jumlah: number;
  total: number;
  status: string;
  meja: number | null;
  dibuat: string;
  kode_bayar: string | null;
  metode: string | null;
};

type Papan = {
  pesanan: PesananStaf[];
  bayar_menunggu: { kode: string; metode: string; total: number; dibuat: string; meja: number | null }[];
  lunas_terakhir: { kode: string; total: number; metode: string; lunas_pada: string }[];
  eskalasi: { nomor: number; alasan: string; dibuat: string }[];
};

const KOLOM = [
  { status: "menunggu pembayaran", judul: "Menunggu pembayaran", aksi: null },
  { status: "dibayar", judul: "Dibayar", aksi: { ke: "diproses", label: "Mulai buat" } },
  { status: "diproses", judul: "Sedang dibuat", aksi: { ke: "siap", label: "Siap" } },
  { status: "siap", judul: "Siap diantar", aksi: { ke: "selesai", label: "Sudah diantar" } },
] as const;

function Masuk({ onMasuk }: { onMasuk: () => void }) {
  const [password, setPassword] = useState("");
  const [galat, setGalat] = useState("");
  const [sibuk, setSibuk] = useState(false);

  // Validasi saat tombol ditekan, bukan saat mengetik.
  async function kirim(e: FormEvent) {
    e.preventDefault();
    if (!password) {
      setGalat("Password wajib diisi.");
      return;
    }
    setGalat("");
    setSibuk(true);
    try {
      await api("/api/staf/masuk", "POST", { password });
      setPassword("");
      onMasuk();
    } catch (err) {
      setGalat((err as Error).message);
    } finally {
      setSibuk(false);
    }
  }

  return (
    <form onSubmit={kirim} noValidate className="m-auto flex w-full max-w-sm flex-col gap-3 rounded-2xl border border-garis bg-kartu p-6">
      <h1 className="text-xl font-semibold">Masuk staf Kopi Kita</h1>
      <label className="flex flex-col gap-1 text-sm">
        Password staf
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
          aria-invalid={!!galat}
          className="rounded-xl border border-redup/50 bg-latar px-3 py-2.5 outline-none focus:border-aksen"
        />
      </label>
      {galat && (
        <p role="alert" className="text-sm text-[#b5463a]">
          {galat}
        </p>
      )}
      <button disabled={sibuk} className="rounded-xl bg-aksen px-4 py-2.5 font-medium text-di-aksen hover:bg-aksen-tua disabled:opacity-50">
        Masuk
      </button>
      <Link href="/" className="text-center text-sm text-redup underline">
        Kembali ke halaman pelanggan
      </Link>
    </form>
  );
}

export default function HalamanStaf() {
  const [papan, setPapan] = useState<Papan | null>(null);
  const [perluMasuk, setPerluMasuk] = useState(false);
  const [galat, setGalat] = useState("");
  const [sibuk, setSibuk] = useState(false);
  const [struk, setStruk] = useState<string | null>(null);
  const [dialogKonfirmasi, tanya] = useKonfirmasi();

  const muat = useCallback(() => {
    api<Papan>("/api/staf/papan")
      .then((d) => {
        setPapan(d);
        setPerluMasuk(false);
      })
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) setPerluMasuk(true);
        else setGalat((e as Error).message);
      });
  }, []);

  useEffect(() => {
    muat();
  }, [muat]);

  useEffect(() => {
    if (perluMasuk) return;
    const t = setInterval(muat, 4000);
    return () => clearInterval(t);
  }, [perluMasuk, muat]);

  async function aksi(url: string, body?: unknown) {
    setGalat("");
    setSibuk(true);
    try {
      await api(url, "POST", body);
    } catch (e) {
      setGalat((e as Error).message);
    } finally {
      setSibuk(false);
      muat();
    }
  }

  async function keluar() {
    await api("/api/staf/keluar", "POST").catch(() => {});
    setPapan(null);
    setPerluMasuk(true);
  }

  if (perluMasuk)
    return (
      <main className="flex min-h-dvh p-4">
        <Masuk onMasuk={muat} />
      </main>
    );

  return (
    <main className="mx-auto flex min-h-dvh max-w-7xl flex-col gap-4 p-4">
      <header className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span aria-hidden className="grid size-10 place-items-center rounded-xl bg-aksen text-xl text-di-aksen">
            ☕
          </span>
          <h1 className="text-lg font-semibold">Kopi Kita · Staf</h1>
        </div>
        <button type="button" onClick={keluar} className="rounded-xl border border-garis px-3 py-2 text-sm hover:bg-kartu">
          Keluar
        </button>
      </header>

      {galat && (
        <p role="alert" className="rounded-lg bg-[#b5463a]/10 px-3 py-2 text-sm text-[#b5463a]">
          {galat}
        </p>
      )}
      {!papan && !galat && <p className="text-redup">Memuat…</p>}

      {papan && (
        <>
          <section className="rounded-2xl border border-garis bg-kartu p-4">
            <h2 className="mb-2 font-semibold">Kasir: pembayaran menunggu ({papan.bayar_menunggu.length})</h2>
            {papan.bayar_menunggu.length === 0 ? (
              <p className="text-sm text-redup">Tidak ada pembayaran yang menunggu.</p>
            ) : (
              <ul className="flex flex-wrap gap-2">
                {papan.bayar_menunggu.map((t) => (
                  <li key={t.kode} className="flex items-center gap-3 rounded-xl border border-garis px-3 py-2">
                    <span className="font-mono font-bold">{t.kode}</span>
                    <span className="text-sm">
                      {rupiah(t.total)} · {t.metode.toUpperCase()} · Meja {t.meja ?? "-"}
                    </span>
                    <button
                      type="button"
                      disabled={sibuk}
                      onClick={() => aksi(`/api/staf/bayar/${t.kode}/konfirmasi`)}
                      className="rounded-lg bg-aksen px-3 py-1.5 text-sm font-medium text-di-aksen disabled:opacity-50"
                    >
                      {t.metode === "tunai" ? "Terima tunai" : "Konfirmasi QRIS"}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            {KOLOM.map((k) => {
              const isi = papan.pesanan.filter((p) => p.status === k.status || (k.status === "dibayar" && p.status === "diterima"));
              return (
                <section key={k.status} className="flex flex-col gap-2 rounded-2xl bg-garis/40 p-3">
                  <h2 className="font-semibold">
                    {k.judul} <span className="text-redup">({isi.length})</span>
                  </h2>
                  {isi.map((p) => (
                    <article key={p.id} className="flex flex-col gap-2 rounded-xl bg-kartu p-3 shadow-sm">
                      <div className="flex items-start justify-between gap-2">
                        <p className="font-medium">
                          {p.jumlah} × {judul(p.nama)}
                        </p>
                        <span className="shrink-0 rounded-full bg-aksen px-2 py-0.5 text-xs font-bold text-di-aksen">
                          Meja {p.meja ?? "?"}
                        </span>
                      </div>
                      <p className="text-xs text-redup">
                        {p.id} · {rupiah(p.total)} · {waktuWIB(p.dibuat)}
                        {p.kode_bayar ? ` · ${p.kode_bayar} (${p.metode})` : ""}
                      </p>
                      <div className="flex gap-2">
                        {k.aksi && (
                          <button
                            type="button"
                            disabled={sibuk}
                            onClick={() => aksi(`/api/staf/pesanan/${p.nomor}/status`, { status: k.aksi.ke })}
                            className="flex-1 rounded-lg bg-aksen px-3 py-1.5 text-sm font-medium text-di-aksen disabled:opacity-50"
                          >
                            {k.aksi.label}
                          </button>
                        )}
                        <button
                          type="button"
                          disabled={sibuk}
                          onClick={async () => {
                            const dibayar = p.status !== "menunggu pembayaran";
                            const yakin = await tanya({
                              judul: `Batalkan ${p.id}?`,
                              pesan: dibayar
                                ? "Pesanan akan dihapus dari papan barista."
                                : "Stok dikembalikan dan tagihan pelanggan ikut dibatalkan.",
                              rincian: (
                                <div className="flex justify-between gap-3">
                                  <span>
                                    {p.jumlah} × {judul(p.nama)}
                                    <span className="block text-xs text-redup">
                                      Meja {p.meja ?? "-"} · {p.kode_bayar ?? "belum dibayar"}
                                    </span>
                                  </span>
                                  <span className="font-semibold">{rupiah(p.total)}</span>
                                </div>
                              ),
                              peringatan: dibayar
                                ? `Pesanan ini sudah dibayar (${(p.metode ?? "").toUpperCase()}). Kembalikan ${rupiah(p.total)} ke pelanggan secara manual.`
                                : undefined,
                              ya: "Ya, batalkan",
                              tidak: "Kembali",
                              bahaya: true,
                            });
                            if (yakin) aksi(`/api/staf/pesanan/${p.nomor}/status`, { status: "dibatalkan" });
                          }}
                          className="rounded-lg border border-garis px-3 py-1.5 text-sm text-redup hover:text-teks disabled:opacity-50"
                        >
                          Batalkan
                        </button>
                      </div>
                    </article>
                  ))}
                  {isi.length === 0 && <p className="text-sm text-redup">Kosong.</p>}
                </section>
              );
            })}
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            <section className="rounded-2xl border border-garis bg-kartu p-4">
              <h2 className="mb-2 font-semibold">Pembayaran lunas terakhir</h2>
              {papan.lunas_terakhir.length === 0 ? (
                <p className="text-sm text-redup">Belum ada.</p>
              ) : (
                <ul className="flex flex-col divide-y divide-garis text-sm">
                  {papan.lunas_terakhir.map((b) => (
                    <li key={b.kode} className="flex items-center justify-between gap-2 py-1.5">
                      <span className="font-mono">{b.kode}</span>
                      <span>
                        {rupiah(b.total)} · {b.metode.toUpperCase()}
                      </span>
                      <span className="text-redup">{waktuWIB(b.lunas_pada)}</span>
                      <button type="button" onClick={() => setStruk(b.kode)} className="text-aksen underline">
                        Struk
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
            <section className="rounded-2xl border border-garis bg-kartu p-4">
              <h2 className="mb-2 font-semibold">Eskalasi terbuka ({papan.eskalasi.length})</h2>
              {papan.eskalasi.length === 0 ? (
                <p className="text-sm text-redup">Tidak ada.</p>
              ) : (
                <ul className="flex flex-col gap-2 text-sm">
                  {papan.eskalasi.map((e) => (
                    <li key={e.nomor} className="flex items-start justify-between gap-3">
                      <span>
                        #{e.nomor} <span className="text-redup">{waktuWIB(e.dibuat)}</span>
                        <br />
                        {e.alasan}
                      </span>
                      <button
                        type="button"
                        disabled={sibuk}
                        onClick={() => aksi(`/api/staf/eskalasi/${e.nomor}/tutup`)}
                        className="shrink-0 rounded-lg border border-garis px-3 py-1 disabled:opacity-50"
                      >
                        Tutup
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </>
      )}

      {struk && <Struk url={`/api/staf/struk/${struk}`} onTutup={() => setStruk(null)} />}
      {dialogKonfirmasi}
    </main>
  );
}
