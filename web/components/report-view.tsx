import Link from "next/link";
import type { ScanResult } from "@/lib/types";
import { CategoryCard } from "./category-card";
import { CopyCode } from "./copy-code";
import { ArrowLeftIcon, ArrowRightIcon, ExternalIcon, ShieldIcon } from "./icons";
import { ScoreRing } from "./score-ring";
import { ShareBar } from "./share-bar";

const GRADE_STORY: Record<string, string> = {
  "A+": "E-posta kimlik doğrulaması ve tarayıcı güvenlik başlıkları neredeyse eksiksiz.",
  A: "Güçlü bir yapılandırma; yalnızca küçük iyileştirmeler kaldı.",
  B: "Sağlam bir temel var, ancak birkaç kritik DNS kaydı veya başlık eksik.",
  C: "Temel korumalar kısmen mevcut; saldırı yüzeyi hâlâ geniş.",
  D: "Önemli eksikler var; e-posta sahteciliği ve tarayıcı saldırılarına açık.",
  F: "Kritik seviye: temel güvenlik kontrollerinin çoğu eksik.",
};

function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleString("tr-TR", {
      day: "2-digit",
      month: "long",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      timeZone: "Europe/Istanbul",
    });
  } catch {
    return iso;
  }
}

function SummaryChip({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone?: string;
}) {
  return (
    <div className="px-5 py-4">
      <div className="mono text-[0.9rem] font-semibold" style={{ color: tone ?? "var(--text)" }}>
        {value}
      </div>
      <div className="mt-1 text-[0.68rem] leading-tight" style={{ color: "var(--faint)" }}>
        {label}
      </div>
    </div>
  );
}

export function ReportView({ result }: { result: ScanResult }) {
  const story = GRADE_STORY[result.grade] ?? "Karne sonucu aşağıdaki kontrollere dayanır.";
  const meta = result.meta;
  const tlsProtocols =
    result.tls.protocols.length > 0 ? result.tls.protocols.join(" · ") : "—";

  return (
    <main className="shell pb-10">
      <div className="flex flex-wrap items-center justify-between gap-3 pt-6">
        <Link href="/" className="btn btn-ghost btn-sm">
          <ArrowLeftIcon size={15} />
          Ana sayfa
        </Link>
        <div className="flex flex-wrap items-center gap-2">
          {result.cached ? (
            <span className="pill">önbellek · 24 saat</span>
          ) : (
            <span className="pill">
              <span className="live-dot" />
              yeni tarama
            </span>
          )}
          <span className="pill mono">{result.duration_ms} ms</span>
        </div>
      </div>

      {result.stale ? (
        <div
          className="mt-4 rounded-xl border px-4 py-3 text-[0.8rem]"
          style={{
            borderColor: "color-mix(in srgb, var(--warn) 35%, transparent)",
            background: "color-mix(in srgb, var(--warn) 8%, transparent)",
            color: "var(--warn)",
          }}
        >
          Canlı tarama şu an tamamlanamadı. En son kaydedilen sonuç gösteriliyor.
        </div>
      ) : null}

      <section className="card fade-up mt-4 overflow-hidden">
        <div className="grid items-center gap-8 p-6 md:grid-cols-[auto_1fr] md:p-8">
          <div className="flex justify-center md:justify-start">
            <ScoreRing score={result.score} grade={result.grade} />
          </div>
          <div className="min-w-0">
            <p className="eyebrow">Güvenlik karnesi · {result.grade_label}</p>
            <h1
              className="mono mt-2 break-all text-[clamp(1.4rem,3.4vw,2.35rem)] font-semibold leading-tight"
              style={{ letterSpacing: "-0.03em" }}
            >
              {result.domain}
            </h1>
            <p className="mt-3 max-w-2xl text-[0.9rem] leading-relaxed text-muted">
              {story}
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-2">
              <span className="pill">tarama {formatDate(result.scanned_at)}</span>
              {result.tls.issuer ? (
                <span className="pill">sertifika: {result.tls.issuer}</span>
              ) : null}
            </div>
            <div className="mt-5 flex flex-wrap gap-2">
              <a href="#rozet" className="btn btn-primary btn-sm">
                Rozet &amp; paylaşım
                <ArrowRightIcon size={14} />
              </a>
              <Link href="/" className="btn btn-sm">
                Başka alan adı tara
              </Link>
            </div>
          </div>
        </div>

        <div
          className="grid grid-cols-2 border-t md:grid-cols-4"
          style={{ borderColor: "var(--border)" }}
        >
          <SummaryChip
            label="geçen kontrol"
            value={`${result.summary.passed}/${result.summary.checks}`}
            tone="var(--good)"
          />
          <SummaryChip
            label="uyarı / eksik"
            value={`${result.summary.warnings} / ${result.summary.failed}`}
            tone="var(--warn)"
          />
          <SummaryChip
            label="TLS sürümleri"
            value={tlsProtocols}
            tone={result.tls.https ? "var(--text)" : "var(--bad)"}
          />
          <SummaryChip
            label="sertifika geçerliliği"
            value={
              result.tls.days_left !== null ? `${result.tls.days_left} gün` : "—"
            }
            tone={
              result.tls.days_left !== null && result.tls.days_left > 15
                ? "var(--good)"
                : "var(--bad)"
            }
          />
        </div>
      </section>

      <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="card card-quiet p-4">
          <p className="eyebrow text-[0.6rem]">HTTP yanıtı</p>
          <p className="mono mt-1.5 text-[0.85rem]">
            {result.http.reachable
              ? `${result.http.scheme?.toUpperCase()} ${result.http.status}`
              : "ulaşılamadı"}
          </p>
          <p className="mt-1 truncate text-[0.68rem]" style={{ color: "var(--faint)" }}>
            {result.http.final_url ?? "—"}
          </p>
        </div>
        <div className="card card-quiet p-4">
          <p className="eyebrow text-[0.6rem]">E-posta kimlik doğrulama</p>
          <p className="mono mt-1.5 flex gap-2 text-[0.7rem]">
            <span style={{ color: meta.spf ? "var(--good)" : "var(--bad)" }}>SPF</span>
            <span style={{ color: meta.dmarc ? "var(--good)" : "var(--bad)" }}>DMARC</span>
            <span style={{ color: meta.caa.length ? "var(--good)" : "var(--bad)" }}>CAA</span>
            <span style={{ color: meta.dnssec ? "var(--good)" : "var(--bad)" }}>DNSSEC</span>
          </p>
          <p className="mt-1 truncate text-[0.68rem]" style={{ color: "var(--faint)" }}>
            {meta.dmarc ?? "DMARC kaydı yok"}
          </p>
        </div>
        <div className="card card-quiet p-4">
          <p className="eyebrow text-[0.6rem]">security.txt</p>
          <p className="mono mt-1.5 text-[0.85rem]" style={{ color: meta.security_txt.found ? "var(--good)" : "var(--bad)" }}>
            {meta.security_txt.found ? "yayında" : "bulunamadı"}
          </p>
          <p className="mt-1 truncate text-[0.68rem]" style={{ color: "var(--faint)" }}>
            {meta.security_txt.contact ?? meta.security_txt.url ?? "—"}
          </p>
        </div>
        <div className="card card-quiet p-4">
          <p className="eyebrow text-[0.6rem]">CT alt alan adı</p>
          <p className="mono mt-1.5 text-[0.85rem]">
            {result.ct.available ? result.ct.subdomains ?? 0 : "veri yok"}
          </p>
          <p className="mt-1 truncate text-[0.68rem]" style={{ color: "var(--faint)" }}>
            {result.ct.risky_count
              ? `${result.ct.risky_count} test/geliştirme benzeri`
              : "riskli kalıp yok"}
          </p>
        </div>
      </div>

      <section className="mt-10" id="kategoriler">
        <div className="flex items-end justify-between gap-4">
          <div>
            <p className="eyebrow">Kategori karnesi</p>
            <h2 className="section-title mt-1.5">100 puanın dağılımı</h2>
          </div>
          <span className="pill hidden sm:inline-flex">
            <ShieldIcon size={13} />
            pasif denetim
          </span>
        </div>
        <div className="mt-5 grid gap-3 lg:grid-cols-2">
          {result.categories.map((category) => (
            <CategoryCard key={category.key} category={category} />
          ))}
        </div>
      </section>

      {result.recipes.length > 0 ? (
        <section className="mt-12" id="receteler">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="eyebrow">Kopyala-yapıştır çözümler</p>
              <h2 className="section-title mt-1.5">
                {result.domain} için düzeltme reçeteleri
              </h2>
              <p className="mt-2 max-w-2xl text-[0.86rem] leading-relaxed text-muted">
                Puan kaybettiren her başlık için alan adınıza özel hazır DNS kaydı
                veya sunucu yapılandırması. Doğrudan sağlayıcınıza yapıştırabilirsiniz.
              </p>
            </div>
            <span className="pill">{result.recipes.length} reçete</span>
          </div>

          <div className="recipe-grid mt-5 lg:grid-cols-2">
            {result.recipes.map((recipe) => (
              <article key={recipe.id} className="card p-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-[0.92rem] font-semibold">{recipe.title}</p>
                    <p className="mt-1.5 text-[0.76rem] leading-relaxed text-muted">
                      {recipe.summary}
                    </p>
                  </div>
                  {recipe.docs ? (
                    <a
                      href={recipe.docs}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="btn btn-ghost btn-sm shrink-0"
                      aria-label="Dokümantasyonu aç"
                    >
                      <ExternalIcon size={14} />
                    </a>
                  ) : null}
                </div>
                <div className="mt-3">
                  <CopyCode
                    code={recipe.code}
                    label={recipe.title}
                    language={recipe.language}
                  />
                </div>
              </article>
            ))}
          </div>
        </section>
      ) : null}

      <section className="mt-12" id="rozet">
        <p className="eyebrow">Paylaşım</p>
        <h2 className="section-title mt-1.5">Karnenizi yayınlayın</h2>
        <div className="card mt-4 p-5 md:p-6">
          <p className="max-w-2xl text-[0.86rem] leading-relaxed text-muted">
            Bu raporun kalıcı bağlantısını paylaşabilir veya sitenize dinamik SVG
            güvenlik rozetini ekleyebilirsiniz. Rozet, son tarama sonucundan beslenir.
          </p>
          <ShareBar
            domain={result.domain}
            grade={result.grade}
            score={result.score}
            badgePath={`/api/badge/${encodeURIComponent(result.domain)}.svg`}
          />
        </div>
      </section>

      <section className="card card-quiet mt-6 p-5">
        <p className="text-[0.76rem] leading-relaxed" style={{ color: "var(--faint)" }}>
          Bu rapor yalnızca herkese açık DNS kayıtları, standart TLS el sıkışması,
          tek bir HTTP isteği ve Certificate Transparency kayıtlarına dayanır.
          Hiçbir aktif zafiyet testi yapılmamıştır. Sonuçlar bilgilendirme amaçlıdır;
          kapsamlı bir sızma testinin yerini tutmaz. Tarama motoru v
          {result.meta.scanner_version}.
        </p>
      </section>
    </main>
  );
}
