import type { ScanResult, Stats } from "./types";

const rawPublicBase = process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000";
const rawServerBase =
  process.env.API_BASE ?? process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000";

export const PUBLIC_API_BASE = rawPublicBase.replace(/\/+$/, "");
const SERVER_API_BASE = rawServerBase.replace(/\/+$/, "");

export function cleanDomain(input: string): string {
  let value = input.trim().toLowerCase();
  value = value.replace(/^[a-z][a-z0-9+.-]*:\/\//, "");
  value = value.split(/[/?#]/)[0];
  value = value.split("@").pop() ?? value;
  value = value.replace(/:\d+$/, "").replace(/\.+$/, "");
  if (value.startsWith("www.")) value = value.slice(4);
  return value;
}

export async function getStats(): Promise<Stats | null> {
  try {
    const response = await fetch(`${SERVER_API_BASE}/api/stats`, {
      next: { revalidate: 60 },
    });
    if (!response.ok) return null;
    return (await response.json()) as Stats;
  } catch {
    return null;
  }
}

export interface ReportResponse {
  data: ScanResult | null;
  error: string | null;
  status: number;
}

export async function getReport(domain: string): Promise<ReportResponse> {
  const cleaned = cleanDomain(domain);
  if (!cleaned) {
    return { data: null, error: "Geçerli bir alan adı girin.", status: 422 };
  }
  try {
    const response = await fetch(
      `${SERVER_API_BASE}/api/report/${encodeURIComponent(cleaned)}`,
      {
        cache: "no-store",
        signal: AbortSignal.timeout(95_000),
      },
    );
    const payload = await response.json().catch(() => null);
    if (!response.ok) {
      const detail =
        (payload && typeof payload.detail === "string" && payload.detail) ||
        "Tarama tamamlanamadı. Lütfen birkaç saniye sonra tekrar deneyin.";
      return { data: null, error: detail, status: response.status };
    }
    return { data: payload as ScanResult, error: null, status: response.status };
  } catch {
    return {
      data: null,
      error:
        "Tarama servisine ulaşılamadı. API çalışıyor mu? (varsayılan: http://127.0.0.1:8000)",
      status: 503,
    };
  }
}

export function badgeUrl(domain: string): string {
  return `${PUBLIC_API_BASE}/api/badge/${encodeURIComponent(domain)}.svg`;
}

export function reportUrl(domain: string): string {
  return `/rapor/${encodeURIComponent(domain)}`;
}
