"use client";

import { useState } from "react";
import type { InfoPesanan, PesananItem } from "@/lib/types";
import { AKTIF, LABEL_STATUS, LANGKAH, posisi } from "@/lib/status";
import { judul, rupiah } from "@/lib/visual-menu";

/** Lima titik status: bayar → dibayar → dibuat → siap → diantar. */
function Langkah({ status }: { status: string }) {
  const kini = posisi(status);
  return (
    <ol className="flex items-center gap-1" aria-label={`Status: ${LABEL_STATUS[status] ?? status}`}>
      {LANGKAH.map((l, i) => {
        const lewat = i < kini;
        const sekarang = i === kini;
        return (
          <li key={l.status} className="flex flex-1 flex-col items-center gap-1">
            <span className="flex w-full items-center">
              <span className={`h-0.5 flex-1 ${i === 0 ? "invisible" : lewat || sekarang ? "bg-aksen" : "bg-garis"}`} />
              <span
                className={`grid size-5 shrink-0 place-items-center rounded-full text-[10px] font-bold ${
                  lewat
                    ? "bg-aksen text-di-aksen"
                    : sekarang
                      ? "bg-aksen text-di-aksen ring-4 ring-aksen/25 motion-safe:animate-pulse"
                      : "bg-garis text-redup"
                }`}
              >
                {lewat ? "✓" : i + 1}
              </span>
              <span className={`h-0.5 flex-1 ${i === LANGKAH.length - 1 ? "invisible" : lewat ? "bg-aksen" : "bg-garis"}`} />
            </span>
            <span className={`text-[10px] ${sekarang ? "font-semibold text-teks" : "text-redup"}`}>{l.label}</span>
          </li>
        );
      })}
    </ol>
  );
}

function Baris({
  p,
  onBatal,
  onStruk,
  sibuk,
}: {
  p: PesananItem;
  onBatal: (id: string) => void;
  onStruk: (kode: string) => void;
  sibuk: boolean;
}) {
  const aktif = AKTIF.has(p.status);
  return (
    <li className="flex flex-col gap-2 rounded-xl border border-garis bg-kartu p-3">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="font-medium leading-tight">
            {p.jumlah} × {judul(p.nama)}
          </p>
          <p className="text-xs text-redup">
            {p.id} · {p.meja ? `Meja ${p.meja}` : "Meja belum dipilih"} · {rupiah(p.total)}
          </p>
        </div>
        <span
          className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-medium ${
            p.status === "selesai"
              ? "bg-[#2f7a4f]/15 text-[#2f7a4f]"
              : p.status === "dibatalkan"
                ? "bg-garis text-redup"
                : "bg-aksen/15 text-aksen"
          }`}
        >
          {LABEL_STATUS[p.status] ?? p.status}
        </span>
      </div>
      {aktif && <Langkah status={p.status} />}
      <div className="flex gap-3 text-sm">
        {p.status === "menunggu pembayaran" && (
          <button type="button" disabled={sibuk} onClick={() => onBatal(p.id)} className="text-redup underline hover:text-teks disabled:opacity-50">
            Batalkan
          </button>
        )}
        {p.kode_bayar && (
          <button type="button" onClick={() => onStruk(p.kode_bayar!)} className="text-aksen underline">
            Lihat struk
          </button>
        )}
      </div>
    </li>
  );
}

/** Daftar pesanan sesi ini, tagihan, dan tombol bayar. */
export default function PesananSaya({
  info,
  sibuk,
  onBayar,
  onBatal,
  onStruk,
}: {
  info: InfoPesanan;
  sibuk: boolean;
  onBayar: () => void;
  onBatal: (id: string) => void;
  onStruk: (kode: string) => void;
}) {
  const [riwayat, setRiwayat] = useState(false);
  const aktif = info.pesanan.filter((p) => AKTIF.has(p.status));
  const lain = info.pesanan.filter((p) => !AKTIF.has(p.status));

  if (!info.pesanan.length)
    return <p className="m-auto text-center text-sm text-redup">Belum ada pesanan. Pilih menu untuk mulai memesan.</p>;

  return (
    <section aria-label="Pesanan saya" className="flex flex-col gap-3">
      {info.tagihan.jumlah > 0 && (
        <div className="flex items-center justify-between gap-3 rounded-xl bg-aksen p-3 text-di-aksen">
          <div>
            <p className="text-xs opacity-80">Tagihan · {info.tagihan.jumlah} pesanan</p>
            <p className="text-lg font-semibold">{rupiah(info.tagihan.total)}</p>
          </div>
          <button
            type="button"
            onClick={onBayar}
            disabled={sibuk}
            className="rounded-xl bg-di-aksen px-4 py-2 font-semibold text-aksen hover:opacity-90 disabled:opacity-50"
          >
            {info.pembayaran ? "Lanjutkan bayar" : "Bayar"}
          </button>
        </div>
      )}

      {aktif.length > 0 && (
        <ul className="flex flex-col gap-2">
          {aktif.map((p) => (
            <Baris key={p.id} p={p} onBatal={onBatal} onStruk={onStruk} sibuk={sibuk} />
          ))}
        </ul>
      )}

      {info.demo && aktif.some((p) => p.status !== "menunggu pembayaran") && (
        <p className="text-xs text-redup">Mode demo: status maju sendiri setiap beberapa detik setelah dibayar.</p>
      )}

      {lain.length > 0 && (
        <div>
          <button type="button" onClick={() => setRiwayat((r) => !r)} aria-expanded={riwayat} className="text-sm text-redup underline">
            {riwayat ? "Sembunyikan" : "Lihat"} riwayat ({lain.length})
          </button>
          {riwayat && (
            <ul className="mt-2 flex flex-col gap-2">
              {lain.map((p) => (
                <Baris key={p.id} p={p} onBatal={onBatal} onStruk={onStruk} sibuk={sibuk} />
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}
