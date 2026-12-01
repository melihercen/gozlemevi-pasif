"""Çevrimdışı birim testleri: alan adı doğrulama, karne eşikleri, reçeteler."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.recipes import build_recipes  # noqa: E402
from engine.scanner import (  # noqa: E402
    ScanError,
    _grade,
    assert_public_ips,
    normalize_domain,
)


class NormalizeDomainTests(unittest.TestCase):
    def test_strips_scheme_path_and_www(self) -> None:
        self.assertEqual(
            normalize_domain("https://www.Example.COM/iletisim?x=1"), "example.com"
        )

    def test_lowercases_and_trims_dot(self) -> None:
        self.assertEqual(normalize_domain("ORNEK.COM."), "ornek.com")

    def test_accepts_subdomains(self) -> None:
        self.assertEqual(normalize_domain("blog.ornek.com.tr"), "blog.ornek.com.tr")

    def test_rejects_ip(self) -> None:
        with self.assertRaises(ScanError):
            normalize_domain("127.0.0.1")

    def test_rejects_localhost_and_internal(self) -> None:
        for value in ("localhost", "sunucu.local", "app.internal", "test"):
            with self.subTest(value=value), self.assertRaises(ScanError):
                normalize_domain(value)

    def test_rejects_empty(self) -> None:
        with self.assertRaises(ScanError):
            normalize_domain("   ")

    def test_converts_idn_to_punycode(self) -> None:
        result = normalize_domain("örnek.com")
        self.assertTrue(result.startswith("xn--"))
        self.assertTrue(result.endswith(".com"))


class SsrfGuardTests(unittest.TestCase):
    def test_accepts_public_addresses(self) -> None:
        assert_public_ips(["8.8.8.8", "1.1.1.1", "2606:4700:4700::1111"])

    def test_rejects_private_and_internal_addresses(self) -> None:
        blocked = [
            "127.0.0.1",
            "10.0.0.5",
            "172.16.4.2",
            "192.168.1.1",
            "169.254.169.254",
            "0.0.0.0",
            "::1",
            "fd00::1",
        ]
        for value in blocked:
            with self.subTest(value=value), self.assertRaises(ScanError):
                assert_public_ips([value])

    def test_rejects_empty_resolution(self) -> None:
        with self.assertRaises(ScanError):
            assert_public_ips([])

    def test_rejects_mixed_public_and_private(self) -> None:
        with self.assertRaises(ScanError):
            assert_public_ips(["8.8.8.8", "10.0.0.1"])


class GradeTests(unittest.TestCase):
    def test_bands(self) -> None:
        cases = [
            (100, "A+"),
            (90, "A+"),
            (89, "A"),
            (80, "A"),
            (79, "B"),
            (65, "B"),
            (64, "C"),
            (50, "C"),
            (49, "D"),
            (35, "D"),
            (34, "F"),
            (0, "F"),
        ]
        for score, expected in cases:
            with self.subTest(score=score):
                self.assertEqual(_grade(score)[0], expected)


class RecipeTests(unittest.TestCase):
    @staticmethod
    def _check(check_id: str, status: str) -> dict:
        return {
            "id": check_id,
            "title": check_id,
            "status": status,
            "points": 0,
            "max_points": 10,
            "detail": "",
            "evidence": None,
        }

    def test_recipes_only_for_failing_checks(self) -> None:
        result = {
            "domain": "ornek.com",
            "checks": [
                self._check("dmarc", "fail"),
                self._check("spf", "pass"),
                self._check("hsts", "warn"),
            ],
        }
        recipes = build_recipes(result)
        ids = {recipe["check_id"] for recipe in recipes}
        self.assertEqual(ids, {"dmarc", "hsts"})
        self.assertNotIn("spf", ids)

    def test_recipe_contains_domain_specific_dmarc(self) -> None:
        result = {
            "domain": "ornek.com.tr",
            "checks": [self._check("dmarc", "fail")],
        }
        [recipe] = build_recipes(result)
        self.assertIn("_dmarc", recipe["code"])
        self.assertIn("rua=mailto:dmarc@ornek.com.tr", recipe["code"])
        self.assertEqual(recipe["language"], "dns")

    def test_docs_link_present(self) -> None:
        result = {"domain": "ornek.com", "checks": [self._check("caa", "fail")]}
        [recipe] = build_recipes(result)
        self.assertTrue(recipe["docs"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
