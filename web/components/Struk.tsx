"use client";

import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { waktuWIB } from "@/lib/status";
import type { DataStruk } from "@/lib/types";
import { judul, rupiah } from "@/lib/visual-menu";

/** Struk pembayaran yang sudah lunas, bisa dicetak. `url` berbeda untuk pelanggan dan staf. */
export default function Struk({ url, onTutup }: { url: string; onTutup: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [data, setData] = useState<DataStruk | null>(null);
  const [galat, setGalat] = useState("");

  useEffect(() => {
    dialog.current?.showModal();
    api<DataStruk>(url)
      .then(setData)
      .catch((e: Error) => setGalat(e.message));
  }, [url]);

  const tutup = () => dialog.current?.close();

  return (
    <dialog
      ref={dialog}
      onClose={onTutup}
      onClick={(e) => e.target === dialog.current && tutup()}
      aria-label="Struk"
      className="struk-dialog m-auto w-[min(92vw,360px)] rounded-2xl bg-transparent p-0 backdrop:bg-black/50 backdrop:backdrop-blur-sm"
    >
      <div className="struk-cetak rounded-2xl bg-white p-5 font-mono text-[13px] text-[#1f1b16] shadow-2xl">
        {galat && <p role="alert">{galat}</p>}
        {!data && !galat && <p>Memuat struk…</p>}
        {data && (
          <>
            <div className="text-center">
              <p className="text-base font-bold">☕ {data.toko.toUpperCase()}</p>
              <p className="text-xs">{data.alamat}</p>
            </div>
            <hr className="my-3 border-dashed border-[#1f1b16]/40" />
            <div className="grid grid-cols-[auto_1fr] gap-x-3 text-xs">
              <span>Kode</span>
              <span className="text-right">{data.kode}</span>
              <span>Waktu</span>
              <span className="text-right">{waktuWIB(data.lunas_pada)}</span>
              <span>Meja</span>
              <span className="text-right">{data.meja ?? "-"}</span>
            </div>
            <hr className="my-3 border-dashed border-[#1f1b16]/40" />
            <ul className="flex flex-col gap-1.5">
              {data.item.map((i) => (
                <li key={i.id}>
                  <p>{judul(i.nama)}</p>
                  <p className="flex justify-between text-xs">
                    <span>
                      {i.jumlah} × {rupiah(i.harga)}
                    </span>
                    <span>{rupiah(i.total)}</span>
                  </p>
                </li>
              ))}
            </ul>
            <hr className="my-3 border-dashed border-[#1f1b16]/40" />
            <p className="flex justify-between text-base font-bold">
              <span>TOTAL</span>
              <span>{rupiah(data.total)}</span>
            </p>
            <p className="flex justify-between text-xs">
              <span>Dibayar ({data.metode.toUpperCase()})</span>
              <span>LUNAS</span>
            </p>
            <hr className="my-3 border-dashed border-[#1f1b16]/40" />
            <p className="text-center text-xs">Terima kasih! Struk simulasi untuk demo.</p>
          </>
        )}
      </div>
      <div className="mt-3 flex gap-2 print:hidden">
        {data && (
          <button type="button" onClick={() => window.print()} className="flex-1 rounded-xl bg-aksen px-4 py-2.5 font-medium text-di-aksen">
            Cetak
          </button>
        )}
        <button type="button" onClick={tutup} className="flex-1 rounded-xl bg-kartu px-4 py-2.5 text-teks">
          Tutup
        </button>
      </div>
    </dialog>
  );
}
