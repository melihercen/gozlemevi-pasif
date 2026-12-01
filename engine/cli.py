"""Terminal arayüzü: python -m engine.cli ornek.com [--json]"""

from __future__ import annotations

import argparse
import json
import sys

from .scanner import ScanError, scan_domain

STATUS_ICON = {"pass": "✓", "warn": "!", "fail": "✗", "info": "i"}


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass

    parser = argparse.ArgumentParser(description="Pasif alan adı güvenlik taraması")
    parser.add_argument("domain", help="Taranacak alan adı (örn. ornek.com)")
    parser.add_argument("--json", action="store_true", help="Ham JSON çıktısı")
    parser.add_argument("--no-ct", action="store_true", help="crt.sh sorgusunu atla")
    args = parser.parse_args()

    try:
        result = scan_domain(args.domain, include_ct=not args.no_ct)
    except ScanError as exc:
        print(f"Hata: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print()
    print(f"  {result['domain']}  —  {result['score']}/100  ({result['grade']})")
    print(f"  {result['grade_label']} · {result['duration_ms']} ms")
    print()
    for category in result["categories"]:
        print(f"  {category['title']}  [{category['score']}/{category['max_points']}]")
        for check in category["checks"]:
            icon = STATUS_ICON.get(check["status"], "·")
            print(
                f"    {icon} {check['title']}: {check['points']}/{check['max_points']} — "
                f"{check['detail']}"
            )
        print()
    if result["recipes"]:
        print("  Önerilen düzeltmeler:")
        for recipe in result["recipes"]:
            print(f"    • {recipe['title']}")
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
