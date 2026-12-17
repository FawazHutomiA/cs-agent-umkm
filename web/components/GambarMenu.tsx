import { useId } from "react";
import { VISUAL, type Visual } from "@/lib/visual-menu";

/** Uap panas: tiga garis yang naik bergantian (animasi di globals.css). */
function Uap({ x, y }: { x: number; y: number }) {
  return (
    <g className="uap" fill="none" stroke="#ffffff" strokeWidth="4" strokeLinecap="round" opacity="0.85">
      {[-16, 0, 16].map((dx, i) => (
        <path
          key={dx}
          style={{ animationDelay: `${i * 0.6}s` }}
          d={`M${x + dx} ${y} c -8 -8 8 -14 0 -22 c -8 -8 8 -14 0 -22`}
        />
      ))}
    </g>
  );
}

function Cangkir({ v }: { v: Extract<Visual, { jenis: "cangkir" }> }) {
  const s = v.kecil ? 0.78 : 1;
  const warna = v.cangkir ?? "#f7f3ee";
  return (
    <g transform={`translate(100 ${v.kecil ? 104 : 100}) scale(${s}) translate(-100 -100)`}>
      <ellipse cx="100" cy="142" rx="70" ry="13" fill="#000" opacity="0.12" />
      <ellipse cx="100" cy="136" rx="66" ry="14" fill="#fbf8f4" stroke="#d9cfc4" strokeWidth="2" />
      <path d="M146 92 c 26 -2 28 32 2 34" fill="none" stroke={warna} strokeWidth="9" />
      <path d="M48 78 h104 l-8 46 c-3 14 -15 16 -44 16 s-41 -2 -44 -16 z" fill={warna} />
      <path d="M48 78 h104 l-2 10 h-100 z" fill="#000" opacity="0.06" />
      <ellipse cx="100" cy="78" rx="52" ry="13" fill={warna} />
      <ellipse cx="100" cy="79" rx="46" ry="10" fill={v.cairan} />
      {v.busa && <ellipse cx="100" cy="79" rx={v.seni ? 40 : 44} ry={v.seni ? 8 : 9} fill={v.busa} opacity={v.seni ? 1 : 0.6} />}
      {v.seni && (
        <path d="M100 85 c -14 -6 -12 -14 -4 -13 c 3 0 4 2 4 3 c 0 -1 1 -3 4 -3 c 8 -1 10 7 -4 13 z" fill={v.cairan} />
      )}
      <path d="M58 92 c 2 18 6 30 12 36" stroke="#fff" strokeWidth="5" strokeLinecap="round" opacity="0.35" fill="none" />
      <Uap x={100} y={58} />
    </g>
  );
}

function Gelas({ v, id }: { v: Extract<Visual, { jenis: "gelas" }>; id: string }) {
  const atas = 40;
  const bawah = 140;
  const tinggi = (bawah - atas - 10) / v.lapisan.length;
  return (
    <g>
      <defs>
        <clipPath id={id}>
          <path d="M64 44 h72 l-7 94 c-1 6 -4 8 -10 8 h-38 c-6 0 -9 -2 -10 -8 z" />
        </clipPath>
      </defs>
      <ellipse cx="100" cy="148" rx="46" ry="8" fill="#000" opacity="0.12" />
      <g clipPath={`url(#${id})`}>
        <rect x="50" y={atas} width="100" height="110" fill="#ffffff" opacity="0.35" />
        {v.lapisan.map((warna, i) => (
          <rect key={i} x="50" y={bawah - (i + 1) * tinggi} width="100" height={tinggi + 1} fill={warna} />
        ))}
        {v.busa && <rect x="50" y={bawah - v.lapisan.length * tinggi - 9} width="100" height="10" fill={v.busa} />}
        {v.es && (
          <g className="es" fill="#ffffff" opacity="0.55" stroke="#ffffff" strokeWidth="1.5">
            {[
              { x: 72, y: 58, r: -12 },
              { x: 100, y: 66, r: 10 },
              { x: 84, y: 86, r: 6 },
            ].map(({ x, y, r }, i) => (
              // rotasi di <g>, animasi di <rect>, agar animasi tidak menimpa rotasi
              <g key={x} transform={`rotate(${r} ${x + 11} ${y + 10})`}>
                <rect x={x} y={y} width="22" height="20" rx="4" style={{ animationDelay: `${i * 0.8}s` }} />
              </g>
            ))}
          </g>
        )}
        <path d="M72 50 l-4 88" stroke="#fff" strokeWidth="6" strokeLinecap="round" opacity="0.4" />
      </g>
      <path d="M64 44 h72 l-7 94 c-1 6 -4 8 -10 8 h-38 c-6 0 -9 -2 -10 -8 z" fill="none" stroke="#ffffff" strokeWidth="3" opacity="0.9" />
      {v.es ? (
        <path d="M112 18 l-6 70" stroke="#3f7d5a" strokeWidth="6" strokeLinecap="round" />
      ) : (
        <Uap x={100} y={36} />
      )}
    </g>
  );
}

function Seduh({ cairan }: { cairan: string }) {
  return (
    <g>
      <ellipse cx="100" cy="148" rx="50" ry="8" fill="#000" opacity="0.12" />
      <path d="M62 30 h76 l-26 40 h-24 z" fill="#f2efe9" stroke="#d6cdc2" strokeWidth="2" />
      <path d="M70 34 h60 l-20 30 h-20 z" fill="#8a5a3a" opacity="0.8" />
      <rect x="84" y="70" width="32" height="6" rx="2" fill="#e5ddd2" />
      <path className="tetes" d="M100 80 v8" stroke={cairan} strokeWidth="3" strokeLinecap="round" />
      <path d="M68 92 h64 c4 0 6 3 5 7 l-6 38 c-1 6 -5 9 -11 9 h-40 c-6 0 -10 -3 -11 -9 l-6 -38 c-1 -4 1 -7 5 -7 z" fill="#ffffff" opacity="0.5" stroke="#fff" strokeWidth="3" />
      <path d="M66 110 h68 l-4 27 c-1 6 -5 9 -11 9 h-38 c-6 0 -10 -3 -11 -9 z" fill={cairan} />
      <path d="M137 98 c 14 2 14 24 -2 26" fill="none" stroke="#fff" strokeWidth="5" opacity="0.8" />
    </g>
  );
}

function Piring({ children }: { children: React.ReactNode }) {
  return (
    <g>
      <ellipse cx="100" cy="128" rx="76" ry="20" fill="#000" opacity="0.1" />
      <ellipse cx="100" cy="122" rx="74" ry="20" fill="#fbf8f4" stroke="#ddd3c8" strokeWidth="2" />
      <ellipse cx="100" cy="120" rx="54" ry="12" fill="#f1ebe3" />
      {children}
    </g>
  );
}

function Makanan({ jenis }: { jenis: "croissant" | "roti" | "pisang" | "kentang" }) {
  if (jenis === "kentang") {
    return (
      <g>
        <ellipse cx="100" cy="146" rx="40" ry="7" fill="#000" opacity="0.12" />
        {[64, 74, 84, 94, 104, 114, 124, 132].map((x, i) => (
          <rect key={x} x={x} y={34 + (i % 3) * 8} width="9" height="70" rx="3" fill={i % 2 ? "#f4c64e" : "#e9b43b"}
            transform={`rotate(${(i - 4) * 4} ${x} 100)`} />
        ))}
        <path d="M60 78 h80 l-10 64 h-60 z" fill="#c8402f" />
        <path d="M60 78 h80 l-2 10 h-76 z" fill="#a83426" />
        <circle cx="100" cy="110" r="12" fill="#fff" opacity="0.9" />
        <path d="M95 110 l4 4 l7 -8" stroke="#c8402f" strokeWidth="3" fill="none" strokeLinecap="round" />
      </g>
    );
  }
  if (jenis === "croissant") {
    // bulan sabit dari lima ruas yang makin kecil ke ujung
    const ruas = [
      { x: 52, y: 112, rx: 13, ry: 9, r: 50 },
      { x: 72, y: 98, rx: 17, ry: 14, r: 30 },
      { x: 100, y: 92, rx: 21, ry: 18, r: 0 },
      { x: 128, y: 98, rx: 17, ry: 14, r: -30 },
      { x: 148, y: 112, rx: 13, ry: 9, r: -50 },
    ];
    return (
      <Piring>
        {[0, 4, 1, 3, 2].map((i) => ruas[i]).map(({ x, y, rx, ry, r }) => ( // ruas tengah digambar terakhir
          <g key={x} transform={`rotate(${r} ${x} ${y})`}>
            <ellipse cx={x} cy={y} rx={rx} ry={ry} fill="#c98535" stroke="#a5651f" strokeWidth="2" />
            <ellipse cx={x} cy={y - ry * 0.35} rx={rx * 0.6} ry={ry * 0.4} fill="#eab66a" opacity="0.8" />
          </g>
        ))}
      </Piring>
    );
  }
  if (jenis === "roti") {
    return (
      <Piring>
        {[{ x: 52, r: -8 }, { x: 92, r: 6 }].map(({ x, r }) => (
          <g key={x} transform={`rotate(${r} ${x + 28} 100)`}>
            <rect x={x} y="74" width="56" height="44" rx="10" fill="#b8712f" />
            <rect x={x + 5} y="79" width="46" height="34" rx="7" fill="#e7b56b" />
            <path d={`M${x + 10} 88 h36 M${x + 10} 98 h30`} stroke="#5b3222" strokeWidth="5" strokeLinecap="round" />
            <path d={`M${x + 14} 106 h10 M${x + 30} 106 h8`} stroke="#f7e27a" strokeWidth="5" strokeLinecap="round" />
          </g>
        ))}
      </Piring>
    );
  }
  return (
    <Piring>
      {[{ x: 58, r: -18 }, { x: 88, r: 4 }, { x: 116, r: 20 }].map(({ x, r }) => (
        <g key={x} transform={`rotate(${r} ${x + 12} 100)`}>
          <ellipse cx={x + 12} cy="100" rx="15" ry="26" fill="#d58a2e" />
          <ellipse cx={x + 10} cy="94" rx="7" ry="14" fill="#f0b55a" opacity="0.8" />
        </g>
      ))}
      {[70, 84, 98, 112, 126, 92, 106].map((x, i) => (
        <circle key={i} cx={x} cy={84 + (i % 3) * 9} r="2" fill="#fff" />
      ))}
    </Piring>
  );
}

/** Ilustrasi satu menu. `besar` dipakai di jendela detail. */
export default function GambarMenu({ nama, besar = false }: { nama: string; besar?: boolean }) {
  const id = useId().replace(/:/g, "");
  const v = VISUAL[nama] ?? ({ jenis: "cangkir", cairan: "#6f4528", busa: "#c08a63" } as Visual);
  return (
    <svg
      viewBox="0 0 200 160"
      role="img"
      aria-label={`Ilustrasi ${nama}`}
      className={`h-full w-full ${besar ? "drop-shadow-xl" : "drop-shadow-md"}`}
    >
      {v.jenis === "cangkir" && <Cangkir v={v} />}
      {v.jenis === "gelas" && <Gelas v={v} id={`g${id}`} />}
      {v.jenis === "seduh" && <Seduh cairan={v.cairan} />}
      {(v.jenis === "croissant" || v.jenis === "roti" || v.jenis === "pisang" || v.jenis === "kentang") && (
        <Makanan jenis={v.jenis} />
      )}
    </svg>
  );
}
