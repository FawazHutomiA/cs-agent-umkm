import type { Pesan } from "@/lib/types";

/** Satu gelembung chat. Teks ditampilkan apa adanya (bukan HTML), baris baru dipertahankan. */
export default function Gelembung({ pesan }: { pesan: Pesan }) {
  const gaya =
    pesan.dari === "saya"
      ? "self-end bg-aksen text-di-aksen"
      : pesan.dari === "sistem"
        ? "self-start border border-garis bg-transparent text-redup"
        : "self-start bg-kartu shadow-sm";
  return (
    <div className={`max-w-[85%] whitespace-pre-wrap break-words rounded-2xl px-3.5 py-2 ${gaya}`}>
      {pesan.teks}
    </div>
  );
}
