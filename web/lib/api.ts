/** Error dari API, dengan kode status HTTP (0 jika server tidak bisa dihubungi). */
export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

/** Panggil API; melempar ApiError dengan pesan dari server jika gagal. */
export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await response.json().catch(() => null);
  if (!response.ok || !data) {
    const message = typeof data?.detail === "string" ? data.detail : "Server tidak bisa dihubungi.";
    throw new ApiError(message, data ? response.status : 0);
  }
  return data as T;
}
