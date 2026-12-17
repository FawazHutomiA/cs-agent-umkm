"use client";

/** Grid nomor meja. Nanti nomor ini bisa terisi otomatis dari QR di meja. */
export default function PilihMeja({
  jumlah,
  terpilih,
  sibuk,
  onPilih,
  onTutup,
}: {
  jumlah: number;
  terpilih: number | null;
  sibuk: boolean;
  onPilih: (nomor: number) => void;
  onTutup: () => void;
}) {
  return (
    <section
      aria-label="Pilih nomor meja"
      className="rounded-2xl border border-garis bg-kartu p-4 shadow-sm"
    >
      <div className="mb-3 flex items-center justify-between gap-3">
        <div>
          <h2 className="font-semibold">Duduk di meja nomor berapa?</h2>
          <p className="text-sm text-redup">Pesanan diantar ke meja ini. Bisa diganti kapan saja.</p>
        </div>
        <button
          type="button"
          onClick={onTutup}
          aria-label="Tutup pilihan meja"
          className="rounded-lg px-2 py-1 text-redup hover:bg-latar"
        >
          ✕
        </button>
      </div>
      <div className="grid grid-cols-4 gap-2 sm:grid-cols-6">
        {Array.from({ length: jumlah }, (_, i) => i + 1).map((nomor) => {
          const aktif = nomor === terpilih;
          return (
            <button
              key={nomor}
              type="button"
              disabled={sibuk}
              onClick={() => onPilih(nomor)}
              aria-pressed={aktif}
              className={`rounded-xl border py-3 text-lg font-semibold disabled:opacity-50 ${
                aktif
                  ? "border-aksen bg-aksen text-di-aksen"
                  : "border-garis hover:border-aksen"
              }`}
            >
              {nomor}
            </button>
          );
        })}
      </div>
    </section>
  );
}
