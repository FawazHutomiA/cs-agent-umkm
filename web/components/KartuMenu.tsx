"use client";

import { MouseEvent, useRef } from "react";
import GambarMenu from "@/components/GambarMenu";
import type { Produk } from "@/lib/types";
import { LATAR, judul, rupiah } from "@/lib/visual-menu";

/** Kartu menu yang sedikit miring mengikuti kursor; klik untuk membuka detail. */
export default function KartuMenu({ produk, onBuka }: { produk: Produk; onBuka: () => void }) {
  const kartu = useRef<HTMLButtonElement>(null);
  const habis = produk.stok === 0;

  function miring(e: MouseEvent<HTMLButtonElement>) {
    const el = kartu.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const r = el.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - 0.5;
    const y = (e.clientY - r.top) / r.height - 0.5;
    el.style.transform = `perspective(700px) rotateX(${-y * 10}deg) rotateY(${x * 12}deg) translateY(-2px)`;
    el.style.setProperty("--kilau-x", `${(x + 0.5) * 100}%`);
    el.style.setProperty("--kilau-y", `${(y + 0.5) * 100}%`);
  }

  function lurus() {
    if (kartu.current) kartu.current.style.transform = "";
  }

  return (
    <button
      ref={kartu}
      type="button"
      onClick={onBuka}
      onMouseMove={miring}
      onMouseLeave={lurus}
      aria-label={`${judul(produk.nama)}, ${rupiah(produk.harga)}${habis ? ", habis" : ""}. Lihat detail`}
      className="kartu-menu group relative flex flex-col overflow-hidden rounded-2xl border border-garis bg-kartu text-left shadow-sm transition-[transform,box-shadow] duration-200 ease-out hover:shadow-lg focus-visible:outline-2 focus-visible:outline-aksen"
    >
      <div className={`relative aspect-[5/4] bg-gradient-to-br ${LATAR[produk.kategori] ?? LATAR.kopi}`}>
        <div className={`absolute inset-2 transition-transform duration-300 group-hover:scale-110 ${habis ? "grayscale" : ""}`}>
          <GambarMenu nama={produk.nama} />
        </div>
        {/* kilau mengikuti kursor */}
        <div
          aria-hidden
          className="pointer-events-none absolute inset-0 opacity-0 transition-opacity group-hover:opacity-100"
          style={{
            background:
              "radial-gradient(circle at var(--kilau-x, 50%) var(--kilau-y, 50%), rgba(255,255,255,0.45), transparent 55%)",
          }}
        />
        {habis && (
          <span className="absolute left-2 top-2 rounded-full bg-teks/80 px-2 py-0.5 text-xs font-medium text-latar">
            Habis
          </span>
        )}
      </div>
      <div className="flex flex-1 flex-col gap-0.5 p-3">
        <span className="font-semibold leading-tight">{judul(produk.nama)}</span>
        <span className="text-sm font-medium text-aksen">{rupiah(produk.harga)}</span>
      </div>
    </button>
  );
}
