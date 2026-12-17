"use client";

import { useEffect, useRef, useState } from "react";
import GambarMenu from "@/components/GambarMenu";
import type { Produk } from "@/lib/types";
import { LABEL_KATEGORI, LATAR, judul, rupiah } from "@/lib/visual-menu";

/**
 * Jendela detail menu. "Pesan" tidak langsung membuat pesanan: pesan dikirim ke agent,
 * yang lalu menyiapkan draf dan meminta konfirmasi seperti biasa.
 */
export default function DetailMenu({
  produk,
  sibuk,
  onTutup,
  onPesan,
}: {
  produk: Produk;
  sibuk: boolean;
  onTutup: () => void;
  onPesan: (jumlah: number) => void;
}) {
  const [jumlah, setJumlah] = useState(1);
  const dialog = useRef<HTMLDialogElement>(null);
  const habis = produk.stok === 0;
  const maks = Math.min(produk.stok, 10);

  useEffect(() => {
    dialog.current?.showModal(); // fokus terkunci di dalam dialog, Esc menutup
  }, []);

  return (
    <dialog
      ref={dialog}
      onClose={onTutup}
      onClick={(e) => e.target === dialog.current && dialog.current?.close()} // klik di luar kartu
      aria-label={judul(produk.nama)}
      className="m-auto w-[min(92vw,440px)] overflow-hidden rounded-3xl bg-kartu p-0 text-teks shadow-2xl backdrop:bg-black/50 backdrop:backdrop-blur-sm"
    >
      <div className={`relative h-64 bg-gradient-to-br ${LATAR[produk.kategori] ?? LATAR.kopi}`}>
        <div className={`kartu-menu absolute inset-4 ${habis ? "grayscale" : ""}`}>
          <GambarMenu nama={produk.nama} besar />
        </div>
        <button
          type="button"
          onClick={() => dialog.current?.close()}
          aria-label="Tutup"
          className="absolute right-3 top-3 grid size-9 place-items-center rounded-full bg-white/80 text-[#1f1b16] hover:bg-white"
        >
          ✕
        </button>
      </div>
      <div className="flex flex-col gap-3 p-5">
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-redup">
            {LABEL_KATEGORI[produk.kategori] ?? produk.kategori}
          </p>
          <h2 className="text-xl font-semibold">{judul(produk.nama)}</h2>
          <p className="mt-1 text-redup">{produk.deskripsi}</p>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-lg font-semibold text-aksen">{rupiah(produk.harga)}</span>
          <span className="text-sm text-redup">{habis ? "Stok habis" : `Sisa ${produk.stok}`}</span>
        </div>
        {!habis && (
          <div className="flex items-center gap-3">
            <div className="flex items-center rounded-xl border border-garis">
              <button
                type="button"
                onClick={() => setJumlah((j) => Math.max(1, j - 1))}
                disabled={jumlah <= 1}
                aria-label="Kurangi"
                className="size-10 text-lg disabled:opacity-40"
              >
                −
              </button>
              <span className="w-8 text-center font-semibold" aria-live="polite">
                {jumlah}
              </span>
              <button
                type="button"
                onClick={() => setJumlah((j) => Math.min(maks, j + 1))}
                disabled={jumlah >= maks}
                aria-label="Tambah"
                className="size-10 text-lg disabled:opacity-40"
              >
                +
              </button>
            </div>
            <button
              type="button"
              disabled={sibuk}
              onClick={() => {
                onPesan(jumlah);
                dialog.current?.close();
              }}
              className="flex-1 rounded-xl bg-aksen px-4 py-2.5 font-medium text-di-aksen hover:bg-aksen-tua disabled:opacity-50"
            >
              Pesan · {rupiah(produk.harga * jumlah)}
            </button>
          </div>
        )}
        <p className="text-xs text-redup">Pesanan dikonfirmasi lewat chat sebelum dibuat.</p>
      </div>
    </dialog>
  );
}
