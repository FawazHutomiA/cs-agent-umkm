import type { Jejak } from "@/lib/types";

/** Tool yang dipakai agent untuk satu balasan. Terlipat secara bawaan; isinya JSON apa adanya. */
export default function JejakTool({ jejak }: { jejak: Jejak[] }) {
  if (!jejak.length) return null;
  return (
    <details className="max-w-[85%] text-xs text-redup">
      <summary className="cursor-pointer select-none">
        Tool dipakai: {jejak.map((j) => j.tool).join(", ")}
      </summary>
      <pre className="mt-1 whitespace-pre-wrap break-words rounded-lg border border-garis bg-kartu p-2">
        {JSON.stringify(jejak, null, 2)}
      </pre>
    </details>
  );
}
