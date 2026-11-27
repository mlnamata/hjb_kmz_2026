// Datová vrstva: živé API (Raspberry Pi přes tunel) s fallbackem na statická demo data (web/public/demo).
// API URL: localStorage("kmz_api") > NEXT_PUBLIC_API_URL > jen demo data.
import type { CaseDetail, CaseRow, Grade, Stats } from "./types";

const ENV_API = process.env.NEXT_PUBLIC_API_URL || "";

export function getApiBase(): string {
  if (typeof window !== "undefined") {
    try {
      const v = window.localStorage.getItem("kmz_api");
      if (v !== null) return v.replace(/\/$/, "");
    } catch {
      /* private mode */
    }
  }
  return ENV_API.replace(/\/$/, "");
}

export function setApiBase(url: string) {
  try {
    window.localStorage.setItem("kmz_api", url.trim());
  } catch {
    /* ignore */
  }
}

export type Source = "live" | "demo";

async function getJson<T>(path: string, demoPath: string): Promise<{ data: T; source: Source }> {
  const base = getApiBase();
  if (base) {
    try {
      const ctrl = new AbortController();
      const t = setTimeout(() => ctrl.abort(), 8000);
      const r = await fetch(base + path, { signal: ctrl.signal, cache: "no-store" });
      clearTimeout(t);
      if (r.ok) return { data: (await r.json()) as T, source: "live" };
    } catch {
      /* fallback */
    }
  }
  const r = await fetch(demoPath, { cache: "no-store" });
  if (!r.ok) throw new Error(`Data nejsou dostupná (${r.status})`);
  return { data: (await r.json()) as T, source: "demo" };
}

export const fetchCases = () => getJson<CaseRow[]>("/cases", "/demo/cases.json");
export const fetchStats = () => getJson<Stats>("/stats", "/demo/stats.json");
export const fetchCase = (id: string, untilHours?: number | null) =>
  getJson<CaseDetail>(
    `/cases/${encodeURIComponent(id)}${untilHours != null ? `?until_hours=${untilHours}` : ""}`,
    `/demo/case/${encodeURIComponent(id)}.json`,
  );

export async function postReview(
  id: string,
  body: { action: "confirm" | "correct" | "unclear"; grade?: Grade | null; reason: string; reviewer: string },
) {
  const base = getApiBase();
  if (!base) throw new Error("Demo režim: revize se neukládá (nastavte API v ⚙).");
  const r = await fetch(`${base}/cases/${encodeURIComponent(id)}/review`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) {
    const j = await r.json().catch(() => ({}));
    throw new Error(j.detail || `Uložení selhalo (${r.status})`);
  }
  return r.json();
}

export function fhirUrl(id: string): string | null {
  const base = getApiBase();
  return base ? `${base}/cases/${encodeURIComponent(id)}/fhir` : null;
}
