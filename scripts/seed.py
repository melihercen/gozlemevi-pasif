"""Tohum veri setini pasif olarak tarar ve istatistik veritabanını doldurur.

Kullanım:
    python scripts/seed.py                 # 24 saatlik önbelleği atlar, hepsini tarar
    python scripts/seed.py --limit 20      # ilk 20 alan adı
    python scripts/seed.py --workers 2 --no-ct
    python scripts/seed.py --refresh       # önbellekte olsa bile yeniden tarar
"""

from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from api import store  # noqa: E402
from engine import ScanError, normalize_domain, scan_domain  # noqa: E402


def read_domains(path: Path) -> list[str]:
    domains: list[str] = []
    seen: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        value = line.strip()
        if not value or value.startswith("#"):
            continue
        try:
            domain = normalize_domain(value)
        except ScanError as exc:
            print(f"  ! atlandı ({value}): {exc}")
            continue
        if domain not in seen:
            seen.add(domain)
            domains.append(domain)
    return domains


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass

    parser = argparse.ArgumentParser(description="Tohum veri setini tara")
    parser.add_argument("--file", default=str(ROOT / "scripts" / "domains.txt"))
    parser.add_argument("--limit", type=int, default=0, help="0 = tümü")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--refresh", action="store_true", help="Önbelleği yok say")
    parser.add_argument("--no-ct", action="store_true", help="crt.sh sorgusunu atla")
    args = parser.parse_args()

    store.init_db()
    domains = read_domains(Path(args.file))
    if args.limit > 0:
        domains = domains[: args.limit]

    print(f"Güvenlik Gözlemevi · {len(domains)} alan adı · {args.workers} eşzamanlı işçi")
    started = time.time()
    completed = 0
    failed = 0
    skipped = 0

    def process(domain: str) -> tuple[str, dict | None, str | None]:
        if not args.refresh and store.get_cached(domain) is not None:
            return domain, None, "cached"
        try:
            return domain, scan_domain(domain, include_ct=not args.no_ct), None
        except ScanError as exc:
            return domain, None, str(exc)
        except Exception as exc:  # pragma: no cover - ağ/altyapı hataları
            return domain, None, f"{type(exc).__name__}: {exc}"

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
        futures = {executor.submit(process, domain): domain for domain in domains}
        for future in as_completed(futures):
            domain, result, error = future.result()
            completed += 1
            if result is not None:
                store.save_scan(result)
                print(
                    f"  [{completed}/{len(domains)}] {domain:<32} "
                    f"{result['score']:>3}/100  {result['grade']:<2}  "
                    f"({result['duration_ms']} ms)"
                )
            elif error == "cached":
                skipped += 1
                print(f"  [{completed}/{len(domains)}] {domain:<32} önbellekten atlandı")
            else:
                failed += 1
                print(f"  [{completed}/{len(domains)}] {domain:<32} HATA: {error}")

    elapsed = time.time() - started
    print()
    print(f"Bitti · {elapsed:.1f} sn · taranan {completed - failed - skipped} · "
          f"önbellek {skipped} · hata {failed}")
    summary = store.stats()
    print(f"Veritabanı · {summary['total_domains']} alan adı · "
          f"ortalama skor {summary['average_score']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
