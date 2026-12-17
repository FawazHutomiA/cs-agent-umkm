/** Label dan urutan status pesanan, sama dengan ALUR_STATUS di api/toko.py. */
export const LANGKAH = [
  { status: "menunggu pembayaran", label: "Bayar" },
  { status: "dibayar", label: "Dibayar" },
  { status: "diproses", label: "Dibuat" },
  { status: "siap", label: "Siap" },
  { status: "selesai", label: "Diantar" },
];

export const LABEL_STATUS: Record<string, string> = {
  "menunggu pembayaran": "Menunggu pembayaran",
  dibayar: "Dibayar, menunggu barista",
  diterima: "Diterima",
  diproses: "Sedang dibuat",
  siap: "Siap diantar",
  selesai: "Sudah diantar",
  dibatalkan: "Dibatalkan",
};

/** Posisi status di LANGKAH; pesanan lama berstatus "diterima" dianggap sudah dibayar. */
export function posisi(status: string) {
  if (status === "diterima") return 1;
  return LANGKAH.findIndex((l) => l.status === status);
}

export const AKTIF = new Set(["menunggu pembayaran", "dibayar", "diterima", "diproses", "siap"]);

/** "2026-12-17 08:30:00" (UTC dari database) -> "17 Des 2026, 15.30 WIB". */
export function waktuWIB(utc: string) {
  const d = new Date(utc.replace(" ", "T") + "Z");
  return (
    d.toLocaleString("id-ID", {
      timeZone: "Asia/Jakarta",
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }) + " WIB"
  );
}
