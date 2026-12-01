import Link from "next/link";
import { RadarIcon } from "./icons";

export function SiteFooter() {
  const year = new Date().getFullYear();
  return (
    <footer className="mt-24 border-t" style={{ borderColor: "var(--border)" }}>
      <div className="shell py-12">
        <div className="grid gap-10 md:grid-cols-[1.4fr_1fr_1fr]">
          <div>
            <div className="brand">
              <span className="brand-mark">
                <RadarIcon size={18} />
              </span>
              <span className="text-[0.95rem]">Güvenlik Gözlemevi</span>
            </div>
            <p
              className="mt-4 max-w-sm text-[0.82rem] leading-relaxed"
              style={{ color: "var(--muted)" }}
            >
              Türkiye&apos;deki alan adlarının e-posta kimlik doğrulaması, TLS ve
              tarayıcı güvenlik başlıkları durumunu pasif yöntemlerle ölçen açık bir
              gözlemevi.
            </p>
            <p className="mt-4 text-[0.72rem]" style={{ color: "var(--faint)" }}>
              Hiçbir aktif zafiyet testi yapılmaz. Yalnızca herkese açık kayıtlar
              sorgulanır.
            </p>
          </div>

          <div>
            <p className="eyebrow mb-3">Keşfet</p>
            <ul className="flex flex-col gap-2">
              <li>
                <Link href="/#tarama" className="footer-link">
                  Alan adı tarama
                </Link>
              </li>
              <li>
                <Link href="/#istatistikler" className="footer-link">
                  Canlı istatistikler
                </Link>
              </li>
              <li>
                <Link href="/#metodoloji" className="footer-link">
                  Puanlama metodolojisi
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <p className="eyebrow mb-3">Motor</p>
            <ul className="flex flex-col gap-2">
              <li>
                <span className="footer-link">13 pasif kontrol</span>
              </li>
              <li>
                <span className="footer-link">SPF · DMARC · CAA · DNSSEC</span>
              </li>
              <li>
                <span className="footer-link">TLS 1.2 / 1.3 · HTTP başlıkları</span>
              </li>
              <li>
                <span className="footer-link">Certificate Transparency</span>
              </li>
            </ul>
          </div>
        </div>

        <div className="hairline my-8" />
        <div
          className="flex flex-col gap-2 text-[0.72rem] sm:flex-row sm:items-center sm:justify-between"
          style={{ color: "var(--faint)" }}
        >
          <span>© {year} Güvenlik Gözlemevi · Türkiye</span>
          <span className="mono">
            veri 24 saatlik önbellekle sunulur · karne bilgilendirme amaçlıdır
          </span>
        </div>
      </div>
    </footer>
  );
}
