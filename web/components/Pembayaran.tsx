"use client";

import qrcode from "qrcode-generator";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { InfoPembayaran, InfoPesanan } from "@/lib/types";
import { judul, rupiah } from "@/lib/visual-menu";

function gambarQr(isi: string) {
  const qr = qrcode(0, "M");
  qr.addData(isi);
  qr.make();
  return qr.createDataURL(6, 12);
}

/**
 * Jendela pembayaran (simulasi): pilih QRIS atau tunai, lalu tunggu lunas.
 * QRIS dilunasi dengan tombol simulasi; tunai dilunasi kasir di halaman /staf.
 */
export default function Pembayaran({
  info,
  meja,
  onTutup,
  onPilihMeja,
  onBerubah,
  onStruk,
}: {
  info: InfoPesanan;
  meja: number | null;
  onTutup: () => void;
  onPilihMeja: () => void;
  onBerubah: () => void;
  onStruk: (kode: string) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  // Pembayaran lama dipakai lagi hanya jika totalnya masih sama dengan tagihan sekarang.
  const lama = info.pembayaran && info.pembayaran.total === info.tagihan.total ? info.pembayaran : null;
  const [bayar, setBayar] = useState<InfoPembayaran | null>(lama);
  const [lunas, setLunas] = useState<string | null>(null);
  const [galat, setGalat] = useState("");
  const [sibuk, setSibuk] = useState(false);
  const belum = info.pesanan.filter((p) => p.status === "menunggu pembayaran");

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  // Tunai: halaman ikut berubah begitu kasir menerima uangnya (info diperbarui berkala oleh induk).
  useEffect(() => {
    if (bayar && !lunas && info.pesanan.some((p) => p.kode_bayar === bayar.kode)) setLunas(bayar.kode);
  }, [info, bayar, lunas]);

  async function pilih(metode: "qris" | "tunai") {
    setGalat("");
    setSibuk(true);
    try {
      setBayar(await api<InfoPembayaran>("/api/bayar", "POST", { metode }));
      onBerubah();
    } catch (e) {
      setGalat((e as Error).message);
    } finally {
      setSibuk(false);
    }
  }

  async function simulasi() {
    if (!bayar) return;
    setGalat("");
    setSibuk(true);
    try {
      await api(`/api/bayar/${bayar.kode}/simulasi`, "POST");
      setLunas(bayar.kode);
      onBerubah();
    } catch (e) {
      setGalat((e as Error).message);
    } finally {
      setSibuk(false);
    }
  }

  const tutup = () => dialog.current?.close();

  return (
    <dialog
      ref={dialog}
      onClose={onTutup}
      onClick={(e) => e.target === dialog.current && tutup()}
      aria-label="Pembayaran"
      className="m-auto w-[min(92vw,420px)] rounded-3xl bg-kartu p-0 text-teks shadow-2xl backdrop:bg-black/50 backdrop:backdrop-blur-sm"
    >
      <div className="flex flex-col gap-4 p-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold">{lunas ? "Pembayaran berhasil" : "Pembayaran"}</h2>
            <p className="text-xs text-redup">Simulasi untuk demo. Tidak ada uang sungguhan.</p>
          </div>
          <button type="button" onClick={tutup} aria-label="Tutup" className="rounded-lg px-2 py-1 text-redup hover:bg-latar">
            ✕
          </button>
        </div>

        {lunas ? (
          <div className="flex flex-col items-center gap-3 py-2 text-center">
            <span className="grid size-16 place-items-center rounded-full bg-[#2f7a4f] text-3xl text-white motion-safe:animate-[pulse_1s_ease-out_1]">
              ✓
            </span>
            <p>
              Lunas <strong>{rupiah(bayar?.total ?? 0)}</strong>. Pesanan diteruskan ke barista dan akan diantar ke
              meja {meja ?? "-"}.
            </p>
            <div className="flex w-full gap-2">
              <button
                type="button"
                onClick={() => {
                  onStruk(lunas);
                  tutup();
                }}
                className="flex-1 rounded-xl bg-aksen px-4 py-2.5 font-medium text-di-aksen hover:bg-aksen-tua"
              >
                Lihat struk
              </button>
              <button type="button" onClick={tutup} className="flex-1 rounded-xl border border-garis px-4 py-2.5">
                Tutup
              </button>
            </div>
          </div>
        ) : !bayar ? (
          <>
            <ul className="flex flex-col gap-1 rounded-xl bg-latar p-3 text-sm">
              {belum.map((p) => (
                <li key={p.id} className="flex justify-between gap-2">
                  <span>
                    {p.jumlah} × {judul(p.nama)}
                  </span>
                  <span>{rupiah(p.total)}</span>
                </li>
              ))}
              <li className="mt-1 flex justify-between border-t border-garis pt-2 font-semibold">
                <span>Total</span>
                <span>{rupiah(info.tagihan.total)}</span>
              </li>
            </ul>
            {meja === null ? (
              <div className="flex flex-col gap-2 rounded-xl border border-aksen/40 p-3 text-sm">
                <p>Pilih nomor meja dulu agar pesanan bisa diantar.</p>
                <button
                  type="button"
                  onClick={() => {
                    tutup();
                    onPilihMeja();
                  }}
                  className="self-start rounded-lg bg-aksen px-3 py-1.5 font-medium text-di-aksen"
                >
                  Pilih meja
                </button>
              </div>
            ) : (
              <>
                <p className="text-sm text-redup">Diantar ke meja {meja}. Pilih cara bayar:</p>
                <div className="grid grid-cols-2 gap-2">
                  {(
                    [
                      ["qris", "QRIS", "Scan QR dari aplikasi e-wallet atau bank"],
                      ["tunai", "Tunai", "Bayar di kasir dengan kode pembayaran"],
                    ] as const
                  ).map(([m, nama, ket]) => (
                    <button
                      key={m}
                      type="button"
                      disabled={sibuk}
                      onClick={() => pilih(m)}
                      className="flex flex-col gap-1 rounded-xl border border-garis p-3 text-left hover:border-aksen disabled:opacity-50"
                    >
                      <span className="font-semibold">{nama}</span>
                      <span className="text-xs text-redup">{ket}</span>
                    </button>
                  ))}
                </div>
              </>
            )}
          </>
        ) : bayar.metode === "qris" ? (
          <div className="flex flex-col items-center gap-3 text-center">
            {bayar.qr && (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={gambarQr(bayar.qr)} alt={`QR simulasi ${bayar.kode}`} className="size-52 rounded-xl bg-white p-2" />
            )}
            <p className="text-2xl font-semibold">{rupiah(bayar.total)}</p>
            <p className="text-xs text-redup">
              Kode {bayar.kode}. QR ini simulasi dan tidak bisa dibayar dengan aplikasi bank. Pada toko sungguhan,
              pembayaran terkonfirmasi otomatis dari penyedia QRIS.
            </p>
            <button
              type="button"
              disabled={sibuk}
              onClick={simulasi}
              className="w-full rounded-xl bg-aksen px-4 py-2.5 font-medium text-di-aksen hover:bg-aksen-tua disabled:opacity-50"
            >
              Simulasikan pembayaran berhasil
            </button>
            <button type="button" onClick={() => setBayar(null)} className="text-sm text-redup underline">
              Ganti metode
            </button>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-3 text-center">
            <p className="text-sm text-redup">Tunjukkan kode ini ke kasir dan bayar</p>
            <p className="text-2xl font-semibold">{rupiah(bayar.total)}</p>
            <p className="rounded-xl border-2 border-dashed border-aksen px-6 py-3 font-mono text-3xl font-bold tracking-widest">
              {bayar.kode}
            </p>
            <p className="text-xs text-redup">Halaman ini berubah sendiri setelah kasir menerima pembayaran.</p>
            {info.demo && (
              <button
                type="button"
                disabled={sibuk}
                onClick={simulasi}
                className="w-full rounded-xl bg-aksen px-4 py-2.5 font-medium text-di-aksen hover:bg-aksen-tua disabled:opacity-50"
              >
                Simulasikan kasir menerima tunai
              </button>
            )}
            <button type="button" onClick={() => setBayar(null)} className="text-sm text-redup underline">
              Ganti metode
            </button>
          </div>
        )}

        {galat && (
          <p role="alert" className="rounded-lg bg-[#b5463a]/10 px-3 py-2 text-sm text-[#b5463a]">
            {galat}
          </p>
        )}
      </div>
    </dialog>
  );
}
