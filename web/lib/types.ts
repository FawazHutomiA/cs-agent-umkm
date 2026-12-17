/** Satu pemanggilan tool oleh agent, dikirim API sebagai `jejak`. */
export type Jejak = {
  tool: string;
  argumen: Record<string, unknown>;
  hasil: Record<string, unknown>;
};

export type BalasanChat = { balasan: string; jejak: Jejak[] };

export type Produk = {
  nama: string;
  harga: number;
  stok: number;
  kategori: string;
  deskripsi: string;
};

export type InfoMeja ={ meja: number | null; jumlah_meja: number };

export type HasilPilihMeja = { meja: number; pesanan_aktif_dipindah: number };

export type Pesan =
  | { dari: "saya"; teks: string }
  | { dari: "cs"; teks: string; jejak: Jejak[] }
  | { dari: "sistem"; teks: string };
