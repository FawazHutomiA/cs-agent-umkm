"use client";

import { useState } from "react";
import KartuMenu from "@/components/KartuMenu";
import type { Produk } from "@/lib/types";
import { LABEL_KATEGORI } from "@/lib/visual-menu";

/** Grid menu dengan filter kategori. */
export default function DaftarMenu({
  produk,
  gagal,
  onBuka,
}: {
  produk: Produk[] | null;
  gagal: boolean;
  onBuka: (p: Produk) => void;
}) {
  const [kategori, setKategori] = useState("semua");
  const daftarKategori = ["semua", ...new Set((produk ?? []).map((p) => p.kategori))];
  const tampil = (produk ?? []).filter((p) => kategori === "semua" || p.kategori === kategori);

  return (
    <section aria-label="Menu" className="flex min-h-0 flex-col gap-3">
      <div className="flex flex-wrap gap-2" role="group" aria-label="Kategori">
        {daftarKategori.map((k) => (
          <button
            key={k}
            type="button"
            onClick={() => setKategori(k)}
            aria-pressed={kategori === k}
            className={`rounded-full px-3.5 py-1.5 text-sm font-medium transition-colors ${
              kategori === k ? "bg-aksen text-di-aksen" : "border border-garis bg-kartu hover:border-aksen"
            }`}
          >
            {k === "semua" ? "Semua" : (LABEL_KATEGORI[k] ?? k)}
          </button>
        ))}
      </div>

      {gagal && <p className="text-sm text-redup">Menu belum bisa dimuat. Tanyakan menu lewat chat.</p>}
      {!produk && !gagal && <p className="text-sm text-redup">Memuat menu…</p>}

      <div className="grid auto-rows-max grid-cols-2 content-start gap-3 overflow-y-auto p-1 pb-4 sm:grid-cols-3">
        {tampil.map((p) => (
          <KartuMenu key={p.nama} produk={p} onBuka={() => onBuka(p)} />
        ))}
      </div>
    </section>
  );
}
