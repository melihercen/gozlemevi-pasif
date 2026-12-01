import type { Metadata, Viewport } from "next";
import "./globals.css";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";

const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "Güvenlik Gözlemevi — Alan adınızın güvenlik karnesi",
    template: "%s · Güvenlik Gözlemevi",
  },
  description:
    "Türkiye'deki alan adlarının SPF, DMARC, DNSSEC, TLS ve HTTP güvenlik başlıkları durumunu pasif yöntemlerle ölçen açık gözlemevi. Hiçbir aktif zafiyet testi yapılmaz.",
  applicationName: "Güvenlik Gözlemevi",
  keywords: [
    "alan adı güvenliği",
    "DMARC",
    "SPF",
    "DNSSEC",
    "TLS",
    "güvenlik başlıkları",
    "Türkiye",
    "pasif tarama",
  ],
  openGraph: {
    title: "Güvenlik Gözlemevi",
    description:
      "Alan adınızın e-posta sahteciliği, TLS ve tarayıcı güvenlik başlıkları karnesini görün.",
    type: "website",
    locale: "tr_TR",
    siteName: "Güvenlik Gözlemevi",
  },
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: dark)", color: "#05090d" },
    { media: "(prefers-color-scheme: light)", color: "#f4f6f4" },
  ],
};

const themeScript = `
(function () {
  try {
    var stored = localStorage.getItem("gg-theme");
    var root = document.documentElement;
    if (stored === "light") {
      root.classList.remove("dark");
      root.classList.add("light");
    } else {
      root.classList.add("dark");
    }
  } catch (e) {}
})();
`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="tr" className="dark" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>
        <SiteHeader />
        <div className="min-h-[70vh]">{children}</div>
        <SiteFooter />
      </body>
    </html>
  );
}
