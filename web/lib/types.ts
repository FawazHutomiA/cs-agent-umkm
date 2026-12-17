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

export type PesananItem = {
  id: string;
  nama: string;
  jumlah: number;
  total: number;
  status: string;
  meja: number | null;
  dibuat: string;
  kode_bayar: string | null;
};

export type InfoPembayaran = {
  kode: string;
  metode: "qris" | "tunai";
  total: number;
  status: "menunggu" | "lunas";
  qr?: string | null;
};

export type InfoPesanan = {
  pesanan: PesananItem[];
  tagihan: { total: number; jumlah: number };
  pembayaran: InfoPembayaran | null;
  alur: string[];
  demo: boolean;
};

export type DataStruk = {
  toko: string;
  alamat: string;
  kode: string;
  metode: string;
  total: number;
  lunas_pada: string;
  meja: number | null;
  item: { id: string; nama: string; jumlah: number; harga: number; total: number }[];
};
