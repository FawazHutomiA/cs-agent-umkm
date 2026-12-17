/** Satu pemanggilan tool oleh agent, dikirim API sebagai `jejak`. */
export type Jejak = {
  tool: string;
  argumen: Record<string, unknown>;
  hasil: Record<string, unknown>;
};

export type BalasanChat = { balasan: string; jejak: Jejak[] };

export type Pesan =
  | { dari: "saya"; teks: string }
  | { dari: "cs"; teks: string; jejak: Jejak[] }
  | { dari: "sistem"; teks: string };
