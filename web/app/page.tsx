import Link from "next/link";
import { ScoreRing } from "@/components/score-ring";
import { SearchBox } from "@/components/search-box";
import { StatsDashboard } from "@/components/stats-dashboard";
import {
  ArrowRightIcon,
  GlobeIcon,
  LayersIcon,
  LockIcon,
  MailIcon,
  RadarIcon,
  ShieldIcon,
  SparkIcon,
  TerminalIcon,
} from "@/components/icons";
import { getStats } from "@/lib/api";
import { gradeColor } from "@/lib/types";

export const dynamic = "force-dynamic";

const SAMPLE_DOMAINS = [
  "trendyol.com",
  "turkiye.gov.tr",
  "akbank.com",
  "isbank.com.tr",
  "hepsiburada.com",
];

const METHOD = [
  {
    key: "email",
    no: "A",
    title: "E-posta sahteciliği ve oltalama",
    points: 35,
    tone: "#2dd4bf",
    icon: MailIcon,
    items: [
      ["SPF kaydı ve -all politikası", 10],
      ["DMARC politikası (p=quarantine/reject)", 15],
      ["CAA kaydı", 5],
      ["DNSSEC imzası", 5],
    ] as [string, number][],
  },
  {
    key: "tls",
    no: "B",
    title: "HTTPS ve TLS şifreleme kalitesi",
    points: 25,
    tone: "#60a5fa",
    icon: LockIcon,
    items: [
      ["Sertifika zinciri ve 15+ gün geçerlilik", 10],
      ["Yalnızca TLS 1.2 / TLS 1.3", 15],
    ] as [string, number][],
  },
  {
    key: "headers",
    no: "C",
    title: "HTTP güvenlik başlıkları",
    points: 25,
    tone: "#c084fc",
    icon: ShieldIcon,
    items: [
      ["Strict-Transport-Security (HSTS)", 8],
      ["Content-Security-Policy (CSP)", 7],
      ["X-Frame-Options / frame-ancestors", 5],
      ["X-Content-Type-Options + Referrer-Policy", 5],
    ] as [string, number][],
  },
  {
    key: "surface",
    no: "D",
    title: "Pasif yüzey ve bilgi ifşası",
    points: 15,
    tone: "#fbbf24",
    icon: LayersIcon,
    items: [
      ["Sürüm bilgisi sızıntısı", 5],
      ["security.txt standardı", 5],
      ["CT alt alan adı analizi", 5],
    ] as [string, number][],
  },
];

const GRADES = [
  ["A+", "90–100"],
  ["A", "80–89"],
  ["B", "65–79"],
  ["C", "50–64"],
  ["D", "35–49"],
  ["F", "0–34"],
];

const PREVIEW_CATEGORIES = [
  { label: "E-posta", score: 32, max: 35, tone: "#2dd4bf" },
  { label: "TLS", score: 25, max: 25, tone: "#60a5fa" },
  { label: "Başlıklar", score: 21, max: 25, tone: "#c084fc" },
  { label: "Yüzey", score: 10, max: 15, tone: "#fbbf24" },
];

const PREVIEW_CHECKS = [
  { label: "DMARC p=reject", status: "pass" },
  { label: "HSTS · 1 yıl", status: "pass" },
  { label: "CSP tanımlı", status: "fail" },
];

export default async function HomePage() {
  const stats = await getStats();

  return (
    <main>
      {/* ------------------------------------------------------------------ */}
      {/* Hero                                                               */}
      {/* ------------------------------------------------------------------ */}
      <section id="tarama" className="shell scroll-mt-20 pt-12 md:pt-20">
        <div className="grid items-center gap-12 lg:grid-cols-[1.12fr_0.88fr]">
          <div className="fade-up">
            <span className="pill">
              <RadarIcon size={13} style={{ color: "var(--accent)" }} />
              Pasif alan adı denetimi · Türkiye
            </span>
            <h1 className="display mt-6 text-[clamp(2.15rem,5.2vw,3.65rem)]">
              Alan adınızın{" "}
              <span
                style={{
                  background: "linear-gradient(100deg, var(--accent), #60a5fa)",
                  WebkitBackgroundClip: "text",
                  backgroundClip: "text",
                  color: "transparent",
                }}
              >
                güvenlik karnesi
              </span>
              , saniyeler içinde.
            </h1>
            <p className="mt-6 max-w-xl text-[0.96rem] leading-relaxed text-muted">
              SPF&apos;ten DNSSEC&apos;e, TLS&apos;ten güvenlik başlıklarına kadar 13
              pasif kontrol. Hiçbir sisteme yük bindirmeden, yalnızca herkese açık
              kayıtlarla 100 puanlık karne ve kopyala-yapıştır çözümler.
            </p>

            <div className="mt-8 max-w-xl">
              <SearchBox />
            </div>

            <div className="mt-3 flex flex-wrap items-center gap-2">
              <span className="mono text-[0.68rem]" style={{ color: "var(--faint)" }}>
                örnek:
              </span>
              {SAMPLE_DOMAINS.map((domain) => (
                <Link
                  key={domain}
                  href={`/rapor/${encodeURIComponent(domain)}`}
                  className="pill transition-colors hover:border-[var(--accent)]"
                >
                  {domain}
                </Link>
              ))}
            </div>

            <div className="mt-10 grid grid-cols-2 gap-x-8 gap-y-4 sm:grid-cols-3">
              {[
                ["%100 pasif", "Aktif sızma testi yok"],
                ["13 kontrol", "4 ağırlıklı kategori"],
                ["A–F karne", "Kopyalanabilir reçeteler"],
                ["TLS 1.2 / 1.3", "Sertifika zinciri"],
                ["7 başlık", "HSTS, CSP, XFO…"],
                ["CT taraması", "Alt alan adı yüzeyi"],
              ].map(([title, desc]) => (
                <div key={title}>
                  <div className="mono text-[0.78rem]" style={{ color: "var(--accent)" }}>
                    {title}
                  </div>
                  <div className="mt-0.5 text-[0.7rem]" style={{ color: "var(--faint)" }}>
                    {desc}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Örnek rapor önizlemesi */}
          <div className="relative mx-auto w-full max-w-md lg:mx-0">
            <div
              aria-hidden
              className="absolute -inset-8 -z-10 rounded-[40px] opacity-70 blur-3xl"
              style={{
                background:
                  "radial-gradient(60% 60% at 50% 40%, rgba(45,212,191,0.22), transparent 70%)",
              }}
            />
            <div className="card fade-up overflow-hidden">
              <div
                className="flex items-center justify-between border-b px-5 py-3"
                style={{ borderColor: "var(--border)" }}
              >
                <span className="flex items-center gap-2">
                  <GlobeIcon size={14} style={{ color: "var(--faint)" }} />
                  <span className="mono text-[0.76rem]">ornek-kurum.com.tr</span>
                </span>
                <span className="pill text-[0.6rem]">örnek rapor</span>
              </div>
              <div className="p-5">
                <div className="flex items-center gap-5">
                  <ScoreRing score={88} grade="A" size={124} stroke={8} />
                  <div className="min-w-0">
                    <p className="eyebrow text-[0.6rem]">Karne</p>
                    <p className="mt-1 text-[0.95rem] font-semibold">Çok iyi</p>
                    <p className="mt-1 text-[0.74rem] leading-relaxed text-muted">
                      E-posta ve TLS tarafı güçlü. Bir başlık katmanı eksik.
                    </p>
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      <span className="pill text-[0.6rem]">10/13 geçti</span>
                      <span className="pill text-[0.6rem]">1 uyarı</span>
                    </div>
                  </div>
                </div>

                <div className="mt-5 flex flex-col gap-3">
                  {PREVIEW_CATEGORIES.map((category) => (
                    <div key={category.label}>
                      <div className="mb-1 flex items-baseline justify-between">
                        <span className="text-[0.72rem]">{category.label}</span>
                        <span
                          className="mono text-[0.64rem]"
                          style={{ color: "var(--faint)" }}
                        >
                          {category.score}/{category.max}
                        </span>
                      </div>
                      <div className="progress" style={{ height: 4 }}>
                        <span
                          style={{
                            width: `${Math.round((category.score / category.max) * 100)}%`,
                            background: category.tone,
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="mt-5 flex flex-col gap-2 border-t pt-4" style={{ borderColor: "var(--border)" }}>
                  {PREVIEW_CHECKS.map((check) => (
                    <div key={check.label} className="flex items-center gap-2.5">
                      <span
                        className="status-dot"
                        style={{
                          marginTop: 0,
                          background:
                            check.status === "pass" ? "var(--good)" : "var(--bad)",
                        }}
                      />
                      <span className="text-[0.74rem]">{check.label}</span>
                      <span
                        className="mono ml-auto text-[0.62rem]"
                        style={{
                          color:
                            check.status === "pass" ? "var(--good)" : "var(--bad)",
                        }}
                      >
                        {check.status === "pass" ? "geçti" : "eksik"}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
              <div
                className="flex items-center justify-between border-t px-5 py-2.5"
                style={{ borderColor: "var(--border)", background: "var(--surface-2)" }}
              >
                <span className="mono text-[0.6rem]" style={{ color: "var(--faint)" }}>
                  13 pasif kontrol
                </span>
                <span className="mono text-[0.6rem]" style={{ color: "var(--faint)" }}>
                  100 puan
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ------------------------------------------------------------------ */}
      {/* Canlı istatistikler                                                */}
      {/* ------------------------------------------------------------------ */}
      <StatsDashboard initialStats={stats} />

      {/* ------------------------------------------------------------------ */}
      {/* Metodoloji                                                         */}
      {/* ------------------------------------------------------------------ */}
      <section id="metodoloji" className="shell mt-24 scroll-mt-24">
        <div className="grid gap-6 md:grid-cols-[1fr_auto] md:items-end">
          <div>
            <p className="eyebrow">Puanlama metodolojisi</p>
            <h2 className="section-title mt-2">
              Karne nasıl hesaplanır?
            </h2>
            <p className="mt-3 max-w-2xl text-[0.9rem] leading-relaxed text-muted">
              Toplam 100 puan dört kategoriye dağıtılır. Her kontrol bağımsız
              puanlanır; kısmi uygulamalar tam puan almaz. Eksik her kontrol için
              alan adınıza özel düzeltme reçetesi üretilir.
            </p>
          </div>
          <span className="pill self-start md:self-auto">
            <SparkIcon size={13} />
            deterministik · 100 puan
          </span>
        </div>

        <div className="mt-7 grid gap-3 md:grid-cols-2">
          {METHOD.map((category) => {
            const Icon = category.icon;
            return (
              <div key={category.key} className="card p-5">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex items-center gap-3">
                    <span
                      className="grid h-9 w-9 place-items-center rounded-xl border"
                      style={{
                        borderColor: `${category.tone}45`,
                        color: category.tone,
                        background: `${category.tone}12`,
                      }}
                    >
                      <Icon size={17} />
                    </span>
                    <div>
                      <h3 className="text-[0.9rem] font-semibold">
                        <span className="mono mr-2 text-[0.72rem]" style={{ color: category.tone }}>
                          {category.no}
                        </span>
                        {category.title}
                      </h3>
                    </div>
                  </div>
                  <span className="mono shrink-0 text-[0.85rem]" style={{ color: category.tone }}>
                    {category.points} puan
                  </span>
                </div>

                <ul className="mt-4 flex flex-col">
                  {category.items.map(([label, points]) => (
                    <li
                      key={label}
                      className="flex items-center justify-between gap-3 border-t py-2 first:border-t-0"
                      style={{ borderColor: "var(--border)" }}
                    >
                      <span className="text-[0.78rem] text-muted">{label}</span>
                      <span className="mono text-[0.7rem]" style={{ color: "var(--faint)" }}>
                        {points}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            );
          })}
        </div>

        <div className="card mt-3 p-5">
          <div className="flex flex-wrap items-center gap-3">
            <span className="eyebrow">Karne ölçeği</span>
            <div className="flex flex-wrap gap-2">
              {GRADES.map(([grade, range]) => (
                <span
                  key={grade}
                  className="mono inline-flex items-center gap-2 rounded-lg border px-2.5 py-1 text-[0.7rem]"
                  style={{
                    color: gradeColor(grade),
                    borderColor: `${gradeColor(grade)}40`,
                    background: `${gradeColor(grade)}10`,
                  }}
                >
                  <b>{grade}</b>
                  <span style={{ color: "var(--faint)" }}>{range}</span>
                </span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ------------------------------------------------------------------ */}
      {/* Nasıl çalışır                                                      */}
      {/* ------------------------------------------------------------------ */}
      <section className="shell mt-24">
        <p className="eyebrow">Nasıl çalışır</p>
        <h2 className="section-title mt-2">Üç adımda pasif denetim</h2>
        <div className="mt-7 grid gap-3 md:grid-cols-3">
          {[
            {
              icon: TerminalIcon,
              title: "Pasif sorgu",
              text: "DNS kayıtları, TLS el sıkışması ve tek bir HTTP isteği. Hedef sisteme yük bindiren hiçbir işlem yapılmaz.",
              code: "dig TXT +short ornek.com",
            },
            {
              icon: LayersIcon,
              title: "Puanlama",
              text: "13 kontrol, 100 puan. Her bulgu kanıtıyla birlikte ağırlıklandırılır ve A+ ile F arasında bir karneye dönüşür.",
              code: "score = 87 → grade A",
            },
            {
              icon: ShieldIcon,
              title: "Çözüm reçetesi",
              text: "Eksik her kontrol için alan adına özel DNS kaydı veya Nginx/Apache yapılandırması tek tıkla kopyalanabilir.",
              code: "_dmarc TXT \"v=DMARC1; p=reject…\"",
            },
          ].map((step, index) => {
            const Icon = step.icon;
            return (
              <div key={step.title} className="card p-5">
                <div className="flex items-center justify-between">
                  <span
                    className="grid h-9 w-9 place-items-center rounded-xl border"
                    style={{
                      borderColor: "var(--border-strong)",
                      color: "var(--accent)",
                      background: "var(--accent-soft)",
                    }}
                  >
                    <Icon size={17} />
                  </span>
                  <span className="mono text-[0.7rem]" style={{ color: "var(--faint)" }}>
                    0{index + 1}
                  </span>
                </div>
                <h3 className="mt-4 text-[0.92rem] font-semibold">{step.title}</h3>
                <p className="mt-2 text-[0.8rem] leading-relaxed text-muted">
                  {step.text}
                </p>
                <div className="mt-4 rounded-lg border px-3 py-2" style={{ borderColor: "var(--border)" }}>
                  <code className="mono text-[0.68rem]" style={{ color: "var(--faint)" }}>
                    {step.code}
                  </code>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* ------------------------------------------------------------------ */}
      {/* Kapanış                                                           */}
      {/* ------------------------------------------------------------------ */}
      <section className="shell mt-24">
        <div
          className="card relative overflow-hidden p-8 md:p-12"
          style={{
            backgroundImage:
              "radial-gradient(80% 140% at 15% 0%, rgba(45,212,191,0.16), transparent 60%)",
          }}
        >
          <p className="eyebrow">Ücretsiz · kayıt gerekmez</p>
          <h2 className="display mt-3 max-w-2xl text-[clamp(1.6rem,3.4vw,2.5rem)]">
            Sizin alan adınız hangi notu alıyor?
          </h2>
          <p className="mt-3 max-w-xl text-[0.9rem] leading-relaxed text-muted">
            Karnenizi saniyeler içinde görün, eksikleri kopyala-yapıştır reçetelerle
            kapatın ve rozetinizi sitenize ekleyin.
          </p>
          <div className="mt-6 max-w-xl">
            <SearchBox />
          </div>
          <Link
            href="/#istatistikler"
            className="btn btn-ghost btn-sm mt-4"
            style={{ paddingLeft: 0 }}
          >
            Türkiye istatistiklerine göz at
            <ArrowRightIcon size={14} />
          </Link>
        </div>
      </section>
    </main>
  );
}
