import type { Event, SearchHit, Source } from "./types";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, init);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail ?? `Request failed (${res.status})`);
  return body as T;
}

const json = (data: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data),
});

export const api = {
  events: () => req<Event[]>("/events"),

  // Ranked (BM25) search on the backend
  search: (q: string, k = 50) => req<SearchHit[]>(`/search?q=${encodeURIComponent(q)}&k=${k}`),

  importUrl: (src: "canvas" | "outlook", url?: string) =>
    req<{ imported: number }>(`/import/${src}/url`, json({ url: url || null })),

  importFile: (src: "canvas" | "outlook", file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return req<{ imported: number }>(`/import/${src}/file`, { method: "POST", body: fd });
  },

  importGradescope: (email?: string, password?: string) =>
    req<{ imported: number }>("/import/gradescope", json({ email: email || null, password: password || null })),

  setDone: (id: string, done: boolean) =>
    req(`/events/${encodeURIComponent(id)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ done }),
    }),

  loadSample: (src: Source | "all") => req<{ imported: number }>(`/sample/${src}`, { method: "POST" }),

  disconnect: (src: Source) => req(`/source/${src}`, { method: "DELETE" }),
};
