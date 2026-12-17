/** Cara menggambar tiap menu. Ilustrasi digambar sebagai SVG di GambarMenu, bukan foto. */
export type Visual =
  | { jenis: "cangkir"; cairan: string; busa?: string; seni?: boolean; kecil?: boolean; cangkir?: string }
  | { jenis: "gelas"; lapisan: string[]; busa?: string; es?: boolean }
  | { jenis: "seduh"; cairan: string }
  | { jenis: "croissant" | "roti" | "pisang" | "kentang" };

export const VISUAL: Record<string, Visual> = {
  espresso: { jenis: "cangkir", cairan: "#3b2416", busa: "#c48a52", kecil: true, cangkir: "#2f2a26" },
  americano: { jenis: "cangkir", cairan: "#2a1810", busa: "#5e3a22" },
  "kopi susu": { jenis: "cangkir", cairan: "#a8714a", busa: "#c99a72", cangkir: "#e9dccb" },
  cappuccino: { jenis: "cangkir", cairan: "#8b5a3c", busa: "#f4eadc", seni: true, cangkir: "#3d6b8a" },
  "caffe latte": { jenis: "cangkir", cairan: "#b07d55", busa: "#f6ecdf", seni: true, cangkir: "#d9a441" },
  "es kopi gula aren": { jenis: "gelas", lapisan: ["#5a3418", "#efe2cf", "#7a4a2a"], es: true },
  v60: { jenis: "seduh", cairan: "#6b3a1c" },
  "matcha latte": { jenis: "gelas", lapisan: ["#f3efe2", "#7fa650"], es: true },
  "cokelat panas": { jenis: "cangkir", cairan: "#5b3222", busa: "#7a4a35", cangkir: "#b5463a" },
  "teh tarik": { jenis: "gelas", lapisan: ["#c98b55"], busa: "#ecd6b4" },
  croissant: { jenis: "croissant" },
  "roti bakar": { jenis: "roti" },
  "pisang goreng": { jenis: "pisang" },
  "kentang goreng": { jenis: "kentang" },
};

/** Warna latar kartu per kategori. */
export const LATAR: Record<string, string> = {
  kopi: "from-[#f3e3d3] to-[#e4c9ad]",
  "non-kopi": "from-[#e6efd9] to-[#cfe0bd]",
  makanan: "from-[#f8e7c8] to-[#efcf98]",
};

export const LABEL_KATEGORI: Record<string, string> = {
  kopi: "Kopi",
  "non-kopi": "Non-kopi",
  makanan: "Makanan",
};

export const rupiah = (n: number) => "Rp" + n.toLocaleString("id-ID");

/** "es kopi gula aren" -> "Es Kopi Gula Aren"; "v60" -> "V60". */
export const judul = (nama: string) => nama.replace(/\b\p{L}/gu, (h) => h.toUpperCase());
