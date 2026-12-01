export type CheckStatus = "pass" | "warn" | "fail" | "info";

export interface Check {
  id: string;
  title: string;
  status: CheckStatus;
  points: number;
  max_points: number;
  detail: string;
  evidence: string | null;
}

export interface Category {
  key: "email" | "tls" | "headers" | "surface" | string;
  title: string;
  description: string;
  score: number;
  max_points: number;
  checks: Check[];
}

export interface Recipe {
  id: string;
  check_id: string;
  title: string;
  summary: string;
  language: string;
  code: string;
  docs: string | null;
}

export interface ScanResult {
  domain: string;
  scanned_at: string;
  duration_ms: number;
  score: number;
  max_score: number;
  grade: string;
  grade_label: string;
  categories: Category[];
  checks: Check[];
  summary: {
    passed: number;
    warnings: number;
    failed: number;
    info: number;
    checks: number;
  };
  ips: string[];
  http: {
    reachable: boolean;
    scheme: string | null;
    status: number | null;
    final_url: string | null;
  };
  tls: {
    https: boolean;
    verified: boolean;
    protocols: string[];
    not_after: string | null;
    days_left: number | null;
    issuer: string | null;
  };
  ct: {
    available: boolean | null;
    certificates: number | null;
    subdomains: number | null;
    risky_count: number | null;
    risky: string[] | null;
  };
  meta: {
    spf: string[] | null;
    dmarc: string | null;
    caa: string[];
    dnssec: boolean;
    security_txt: { found: boolean; url: string | null; contact: string | null };
    connect_host?: string;
    scanner_version: string;
  };
  recipes: Recipe[];
  cached?: boolean;
  cache_age_seconds?: number;
  stale?: boolean;
}

export interface GradeCount {
  grade: string;
  count: number;
  pct: number;
}

export interface MissingItem {
  id: string;
  title: string;
  count: number;
  pct: number;
}

export interface CategoryAverage {
  key: string;
  score: number;
  max_points: number;
  pct: number;
}

export interface RecentScan {
  domain: string;
  score: number;
  grade: string;
  scanned_at: string;
}

export interface Stats {
  total_domains: number;
  total_scans: number;
  average_score: number;
  dmarc_missing_pct: number;
  spf_missing_pct: number;
  csp_missing_pct: number;
  hsts_missing_pct: number;
  dnssec_missing_pct: number;
  security_txt_missing_pct: number;
  testing_exposed_pct: number;
  grade_distribution: GradeCount[];
  top_missing: MissingItem[];
  category_averages: CategoryAverage[];
  recent: RecentScan[];
  updated_at: string;
}

export const GRADE_COLORS: Record<string, string> = {
  "A+": "#2dd4bf",
  A: "#34d399",
  B: "#a3e635",
  C: "#fbbf24",
  D: "#fb923c",
  F: "#f87171",
};

export function gradeColor(grade: string): string {
  return GRADE_COLORS[grade] ?? "#8ea6b2";
}

export const CATEGORY_META: Record<
  string,
  { short: string; max: number; tone: string }
> = {
  email: { short: "E-posta", max: 35, tone: "#2dd4bf" },
  tls: { short: "TLS", max: 25, tone: "#60a5fa" },
  headers: { short: "Başlıklar", max: 25, tone: "#c084fc" },
  surface: { short: "Yüzey", max: 15, tone: "#fbbf24" },
};
