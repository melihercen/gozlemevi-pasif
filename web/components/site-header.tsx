import Link from "next/link";
import { RadarIcon } from "./icons";
import { ThemeToggle } from "./theme-toggle";

export function SiteHeader() {
  return (
    <header className="site-header">
      <div className="shell flex h-16 items-center gap-5">
        <Link href="/" className="brand" aria-label="Güvenlik Gözlemevi ana sayfa">
          <span className="brand-mark">
            <RadarIcon size={19} />
          </span>
          <span className="flex flex-col leading-none">
            <span className="text-[0.95rem]">Güvenlik Gözlemevi</span>
            <span
              className="mono mt-1 text-[0.58rem] uppercase tracking-[0.22em]"
              style={{ color: "var(--faint)" }}
            >
              pasif denetim · tr
            </span>
          </span>
        </Link>

        <nav className="ml-auto hidden items-center gap-6 md:flex" aria-label="Ana menü">
          <Link href="/#tarama" className="nav-link">
            Tarama
          </Link>
          <Link href="/#istatistikler" className="nav-link">
            İstatistikler
          </Link>
          <Link href="/#metodoloji" className="nav-link">
            Metodoloji
          </Link>
        </nav>

        <div className="ml-auto flex items-center gap-1.5 md:ml-0">
          <ThemeToggle />
          <Link href="/#tarama" className="btn btn-primary btn-sm hidden sm:inline-flex">
            Alan adı tara
          </Link>
        </div>
      </div>
    </header>
  );
}
