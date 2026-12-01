"""Güvenlik Gözlemevi — pasif alan adı denetim motoru."""

from .scanner import ScanError, normalize_domain, scan_domain
from .recipes import build_recipes

__all__ = ["ScanError", "normalize_domain", "scan_domain", "build_recipes"]
__version__ = "1.0.0"
