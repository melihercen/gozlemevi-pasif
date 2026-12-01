"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PUBLIC_API_BASE } from "@/lib/api";
import { CATEGORY_META, gradeColor, type Stats } from "@/lib/types";
import { ArrowRightIcon, TerminalIcon } from "./icons";

const numberFormat = new Intl.NumberFormat("tr-TR");

function formatMoment(iso: string): string {
  try {
    return new Date(iso).toLocaleString("tr-TR", {
      day: "2-digit",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
      timeZone: "Europe/Istanbul",
    });
  } catch {
    return iso.slice(0, 16).replace("T", " ");
  }
}

interface TooltipPayload {
  payload?: { grade: string; count: number; pct: number };
}

function GradeTooltip({ active, payload }: { active?: boolean; payload?: TooltipPayload[] }) {
  if (!active || !payload?.length || !payload[0].payload) return null;
  const item = payload[0].payload;
  return (
    <div className="chart-tooltip">
      <span className="mono" style={{ color: gradeColor(item.grade) }}>
        {item.grade}
      </span>{" "}
      · <b>{item.count}</b> alan adı ({item.pct}%)
    </div>
  );
}

export function StatsDashboard({ initialStats }: { initialStats: Stats | null }) {
  const [stats, setStats] = useState<Stats | null>(initialStats);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    let cancelled = false;

    async function refresh() {
      try {
        const response = await fetch(`${PUBLIC_API_BASE}/api/stats`, {
          cache: "no-store",
        });
        if (!response.ok) return;
        const data = (await response.json()) as Stats;
        if (!cancelled) setStats(data);
      } catch {
        /* sessizce yoksay — eldeki veri gösterilmeye devam eder */
      }
    }

    const timer = window.setInterval(refresh, 60_000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  if (!stats || stats.total_domains === 0) {
    return (
      <section id="istatistikler" className="shell mt-24 scroll-mt-24">
        <div className="card p-8 md:p-12">
          <p className="eyebrow">Canlı gözlemevi</p>
          <h2 className="section-title mt-2">Henüz veri toplanmadı</h2>
          <p className="mt-3 max-w-xl text-[0.88rem] leading-relaxed text-muted">
            İstatistik panosu, taranan alan adlarının anonim verilerinden beslenir.
            Tohum veri setini tarayarak panoyu doldurabilirsiniz.
          </p>
          <div className="code-block mt-6 max-w-lg">
            <div className="code-head">
              <span>Tohum tarama</span>
              <TerminalIcon size={14} />
            </div>
            <pre>python scripts/seed.py --workers 4</pre>
          </div>
          <Link href="/#tarama" className="btn btn-primary mt-6">
            İlk taramayı başlat
            <ArrowRightIcon size={16} />
          </Link>
        </div>
      </section>
    );
  }

  const tiles = [
    {
      label: "Taranan alan adı",
      value: numberFormat.format(stats.total_domains),
      suffix: `${numberFormat.format(stats.total_scans)} tarama`,
      tone: "var(--text)",
    },
    {
      label: "Ortalama güvenlik skoru",
      value: stats.average_score.toFixed(1),
      suffix: "100 üzerinden",
      tone: "var(--accent)",
    },
    {
      label: "DMARC'ı zayıf veya yok",
      value: `%${stats.dmarc_missing_pct}`,
      suffix: "e-posta sahteciliğine açık",
      tone: stats.dmarc_missing_pct > 50 ? "var(--bad)" : "var(--warn)",
    },
    {
      label: "CSP başlığı eksik",
      value: `%${stats.csp_missing_pct}`,
      suffix: "XSS'e karşı korumasız",
      tone: stats.csp_missing_pct > 50 ? "var(--bad)" : "var(--warn)",
    },
  ];

  return (
    <section id="istatistikler" className="shell mt-24 scroll-mt-24">
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="eyebrow">Canlı gözlemevi</p>
          <h2 className="section-title mt-2">Türkiye web güvenliği, şu anda.</h2>
          <p className="mt-2 max-w-2xl text-[0.88rem] leading-relaxed text-muted">
            Her tarama anonimleştirilmiş metrik olarak bu panoya eklenir. Aynı alan
            adının en güncel sonucu esas alınır.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="pill">
            <span className="live-dot" />
            canlı
          </span>
          <span className="pill">
            güncelleme {formatMoment(stats.updated_at)}
          </span>
        </div>
      </div>

      <div className="mt-7 grid grid-cols-2 gap-3 lg:grid-cols-4">
        {tiles.map((tile) => (
          <div key={tile.label} className="stat-tile">
            <div className="stat-value" style={{ color: tile.tone }}>
              {tile.value}
            </div>
            <div className="stat-label mt-2">{tile.label}</div>
            <div className="mono mt-1.5 text-[0.65rem]" style={{ color: "var(--faint)" }}>
              {tile.suffix}
            </div>
          </div>
        ))}
      </div>

      <div className="mt-3 grid gap-3 lg:grid-cols-[1.3fr_1fr]">
        <div className="card p-5 md:p-6">
          <div className="flex items-baseline justify-between gap-4">
            <h3 className="text-[0.95rem] font-semibold">Karne dağılımı</h3>
            <span className="mono text-[0.68rem]" style={{ color: "var(--faint)" }}>
              {numberFormat.format(stats.total_domains)} site
            </span>
          </div>
          <div className="mt-4 h-[210px] w-full">
            {mounted ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={stats.grade_distribution ?? []}
                  margin={{ top: 8, right: 4, bottom: 0, left: 4 }}
                  barCategoryGap="28%"
                >
                  <XAxis
                    dataKey="grade"
                    axisLine={false}
                    tickLine={false}
                    tick={{ fill: "var(--muted)", fontSize: 12 }}
                    dy={6}
                  />
                  <YAxis hide />
                  <Tooltip
                    cursor={{ fill: "var(--surface-2)", radius: 6 }}
                    content={<GradeTooltip />}
                  />
                  <Bar
                    dataKey="count"
                    radius={[6, 6, 2, 2]}
                    maxBarSize={54}
                    isAnimationActive={false}
                  >
                    {(stats.grade_distribution ?? []).map((entry) => (
                      <Cell key={entry.grade} fill={gradeColor(entry.grade)} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full w-full animate-pulse rounded-xl bg-[var(--surface-2)]" />
            )}
          </div>
        </div>

        <div className="card p-5 md:p-6">
          <div className="flex items-baseline justify-between gap-4">
            <h3 className="text-[0.95rem] font-semibold">Kategori ortalamaları</h3>
            <span className="mono text-[0.68rem]" style={{ color: "var(--faint)" }}>
              puan / max
            </span>
          </div>
          <div className="mt-5 flex flex-col gap-4">
            {(stats.category_averages ?? []).map((category) => {
              const meta = CATEGORY_META[category.key];
              if (!meta) return null;
              return (
                <div key={category.key}>
                  <div className="mb-1.5 flex items-baseline justify-between gap-3">
                    <span className="text-[0.82rem]">{meta.short}</span>
                    <span className="mono text-[0.72rem]" style={{ color: "var(--muted)" }}>
                      {category.score} / {category.max_points}
                    </span>
                  </div>
                  <div className="progress">
                    <span
                      style={{
                        width: `${Math.max(2, Math.min(100, category.pct))}%`,
                        background: meta.tone,
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
          <div className="hairline my-5" />
          <p className="text-[0.74rem] leading-relaxed" style={{ color: "var(--faint)" }}>
            E-posta kimlik doğrulaması (SPF, DMARC, CAA, DNSSEC) 35 puanla en ağır
            kategoridir.
          </p>
        </div>
      </div>

      <div className="mt-3 grid gap-3 lg:grid-cols-2">
        <div className="card p-5 md:p-6">
          <div className="flex items-baseline justify-between gap-4">
            <h3 className="text-[0.95rem] font-semibold">En sık eksik kontroller</h3>
            <span className="mono text-[0.68rem]" style={{ color: "var(--faint)" }}>
              başarısız siteler
            </span>
          </div>
          <ul className="mt-4 flex flex-col">
            {(stats.top_missing ?? []).map((item) => (
              <li key={item.id} className="check-row">
                <div className="py-3">
                  <div className="flex items-center justify-between gap-3">
                    <span className="text-[0.82rem]">{item.title}</span>
                    <span className="mono text-[0.72rem]" style={{ color: "var(--bad)" }}>
                      %{item.pct}
                    </span>
                  </div>
                  <div className="progress mt-2">
                    <span
                      style={{
                        width: `${Math.max(2, item.pct)}%`,
                        background: "var(--bad)",
                      }}
                    />
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div className="card p-5 md:p-6">
          <div className="flex items-baseline justify-between gap-4">
            <h3 className="text-[0.95rem] font-semibold">Son taramalar</h3>
            <span className="mono text-[0.68rem]" style={{ color: "var(--faint)" }}>
              Europe/Istanbul
            </span>
          </div>
          <ul className="mt-3 flex flex-col">
            {(stats.recent ?? []).map((item) => (
              <li key={`${item.domain}-${item.scanned_at}`} className="check-row">
                <Link
                  href={`/rapor/${encodeURIComponent(item.domain)}`}
                  className="flex items-center gap-3 py-2.5 transition-opacity hover:opacity-80"
                >
                  <span
                    className="grade-chip shrink-0"
                    style={{ color: gradeColor(item.grade) }}
                  >
                    {item.grade}
                  </span>
                  <span className="mono min-w-0 flex-1 truncate text-[0.8rem]">
                    {item.domain}
                  </span>
                  <span className="mono text-[0.7rem]" style={{ color: "var(--faint)" }}>
                    {formatMoment(item.scanned_at)}
                  </span>
                  <ArrowRightIcon size={14} style={{ color: "var(--faint)" }} />
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
