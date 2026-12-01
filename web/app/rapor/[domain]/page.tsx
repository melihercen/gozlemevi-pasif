import type { Metadata } from "next";
import Link from "next/link";
import { SearchBox } from "@/components/search-box";
import { ReportView } from "@/components/report-view";
import { ArrowLeftIcon, RadarIcon } from "@/components/icons";
import { cleanDomain, getReport } from "@/lib/api";

type Props = { params: Promise<{ domain: string }> };

function safeDecode(value: string): string {
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { domain } = await params;
  const clean = cleanDomain(safeDecode(domain));
  return {
    title: `${clean} güvenlik karnesi`,
    description: `${clean} alan adının SPF, DMARC, CAA, DNSSEC, TLS ve HTTP güvenlik başlıkları karnesi. Pasif denetim, 100 puan üzerinden A–F.`,
    alternates: { canonical: `/rapor/${encodeURIComponent(clean)}` },
    openGraph: {
      title: `${clean} güvenlik karnesi`,
      description: "Pasif alan adı güvenlik denetimi ve düzeltme reçeteleri.",
    },
  };
}

export default async function ReportPage({ params }: Props) {
  const { domain } = await params;
  const requested = safeDecode(domain);
  const clean = cleanDomain(requested);
  const report = await getReport(requested);

  if (!report.data) {
    return (
      <main className="shell py-14">
        <Link href="/" className="btn btn-ghost btn-sm">
          <ArrowLeftIcon size={15} />
          Ana sayfa
        </Link>
        <div className="card mt-5 max-w-2xl p-7 md:p-9">
          <span
            className="grid h-11 w-11 place-items-center rounded-xl border"
            style={{
              borderColor: "var(--border-strong)",
              color: "var(--bad)",
              background: "color-mix(in srgb, var(--bad) 10%, transparent)",
            }}
          >
            <RadarIcon size={20} />
          </span>
          <p className="eyebrow mt-5">Tarama tamamlanamadı</p>
          <h1 className="display mt-2 text-[1.7rem]">
            {clean ? `${clean} taranamadı` : "Geçersiz alan adı"}
          </h1>
          <p className="mt-3 text-[0.9rem] leading-relaxed text-muted">
            {report.error ??
              "Alan adı çözümlenemedi veya güvenlik nedeniyle tarama reddedildi."}
          </p>
          <p className="mt-2 text-[0.78rem]" style={{ color: "var(--faint)" }}>
            Özel ağlar, yerel adresler ve IP adresleri taranamaz. Alan adını yazım
            hatası açısından kontrol edin.
          </p>
          <div className="mt-7 max-w-lg">
            <SearchBox defaultValue={clean} autoFocus />
          </div>
        </div>
      </main>
    );
  }

  return <ReportView result={report.data} />;
}
