"use client";

import { ReactNode, useCallback, useEffect, useRef, useState } from "react";

export type OpsiKonfirmasi = {
  judul: string;
  pesan?: ReactNode;
  /** Ringkasan hal yang dikonfirmasi, misalnya nama dan jumlah pesanan. */
  rincian?: ReactNode;
  /** Catatan peringatan berwarna, misalnya soal pengembalian uang. */
  peringatan?: ReactNode;
  ya?: string;
  tidak?: string;
  /** Tombol "ya" berwarna merah untuk tindakan yang tidak bisa dibatalkan. */
  bahaya?: boolean;
};

type Permintaan = OpsiKonfirmasi & { selesai: (jawab: boolean) => void };

/**
 * Pengganti window.confirm dengan dialog bergaya toko.
 *
 *   const [dialog, tanya] = useKonfirmasi();
 *   if (await tanya({ judul: "Batalkan pesanan?" })) ...
 *   return <>{...}{dialog}</>;
 */
export function useKonfirmasi(): [ReactNode, (opsi: OpsiKonfirmasi) => Promise<boolean>] {
  const [minta, setMinta] = useState<Permintaan | null>(null);

  const tanya = useCallback(
    (opsi: OpsiKonfirmasi) =>
      new Promise<boolean>((selesai) => {
        setMinta({ ...opsi, selesai });
      }),
    [],
  );

  const dialog = minta ? (
    <DialogKonfirmasi
      key={minta.judul}
      opsi={minta}
      onJawab={(jawab) => {
        minta.selesai(jawab);
        setMinta(null);
      }}
    />
  ) : null;

  return [dialog, tanya];
}

function DialogKonfirmasi({ opsi, onJawab }: { opsi: OpsiKonfirmasi; onJawab: (jawab: boolean) => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const tombolTidak = useRef<HTMLButtonElement>(null);
  const jawaban = useRef(false);

  useEffect(() => {
    dialog.current?.showModal();
    tombolTidak.current?.focus(); // pilihan aman lebih dulu
  }, []);

  function tutup(jawab: boolean) {
    jawaban.current = jawab;
    dialog.current?.close();
  }

  return (
    <dialog
      ref={dialog}
      onClose={() => onJawab(jawaban.current)}
      onClick={(e) => e.target === dialog.current && tutup(false)}
      aria-labelledby="judul-konfirmasi"
      className="konfirmasi m-auto w-[min(92vw,400px)] rounded-3xl bg-kartu p-0 text-teks shadow-2xl backdrop:bg-black/50 backdrop:backdrop-blur-sm"
    >
      <div className="flex flex-col gap-4 p-6">
        <div className="flex items-start gap-3">
          <span
            aria-hidden
            className={`grid size-11 shrink-0 place-items-center rounded-full text-xl ${
              opsi.bahaya ? "bg-[#b5463a]/15 text-[#b5463a]" : "bg-aksen/15 text-aksen"
            }`}
          >
            {opsi.bahaya ? "!" : "?"}
          </span>
          <div className="flex min-w-0 flex-col gap-1 pt-1">
            <h2 id="judul-konfirmasi" className="text-lg font-semibold leading-tight">
              {opsi.judul}
            </h2>
            {opsi.pesan && <p className="text-sm text-redup">{opsi.pesan}</p>}
          </div>
        </div>

        {opsi.rincian && <div className="rounded-xl bg-latar px-4 py-3 text-sm">{opsi.rincian}</div>}

        {opsi.peringatan && (
          <p className="rounded-xl border border-[#c98a2b]/40 bg-[#c98a2b]/10 px-4 py-3 text-sm text-teks">
            {opsi.peringatan}
          </p>
        )}

        <div className="flex gap-2">
          <button
            ref={tombolTidak}
            type="button"
            onClick={() => tutup(false)}
            className="flex-1 rounded-xl border border-garis px-4 py-2.5 font-medium hover:bg-latar"
          >
            {opsi.tidak ?? "Kembali"}
          </button>
          <button
            type="button"
            onClick={() => tutup(true)}
            className={`flex-1 rounded-xl px-4 py-2.5 font-medium ${
              opsi.bahaya ? "bg-[#b5463a] text-white hover:bg-[#9c3b31]" : "bg-aksen text-di-aksen hover:bg-aksen-tua"
            }`}
          >
            {opsi.ya ?? "Ya"}
          </button>
        </div>
      </div>
    </dialog>
  );
}
