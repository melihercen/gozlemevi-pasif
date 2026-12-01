"""
Pasif alan adı güvenlik tarama motoru.

Hiçbir aktif zafiyet testi yapılmaz. Yalnızca:
  * Herkese açık DNS kayıtları (TXT/SPF, DMARC, CAA, DNSKEY)
  * Standart TLS el sıkışmaları (sertifika + protokol sürümü)
  * Tek bir GET isteği (yanıt başlıkları) + security.txt
  * Genel Certificate Transparency kayıtları (crt.sh)
kullanılır. Toplam 100 puan üzerinden karne üretilir.
"""

from __future__ import annotations

import datetime as dt
import ipaddress
import os
import re
import socket
import ssl
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote, urljoin, urlparse

import dns.exception
import dns.flags
import dns.resolver
import httpx

try:  # opsiyonel: kök .env dosyasını motor da okuyabilsin
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:  # pragma: no cover
    pass

from .recipes import build_recipes

USER_AGENT = os.getenv(
    "SCANNER_USER_AGENT",
    "GuvenlikGozlemevi/1.0 (pasif alan adi denetimi)",
)

CATEGORIES: list[tuple[str, str, int, str]] = [
    (
        "email",
        "E-posta Sahteciliği ve Oltalama Koruması",
        35,
        "SPF, DMARC, CAA ve DNSSEC kayıtlarıyla marka taklitçiliğine karşı duruş.",
    ),
    (
        "tls",
        "HTTPS ve TLS Şifreleme Kalitesi",
        25,
        "Sertifika zinciri, geçerlilik süresi ve desteklenen TLS sürümleri.",
    ),
    (
        "headers",
        "HTTP Güvenlik Başlıkları",
        25,
        "Tarayıcıyı XSS, clickjacking ve downgrade saldırılarına karşı yönlendiren başlıklar.",
    ),
    (
        "surface",
        "Pasif Yüzey ve Bilgi İfşası",
        15,
        "Sürüm sızıntısı, güvenlik iletişim kanalı ve unutulmuş test ortamları.",
    ),
]

GRADE_BANDS: list[tuple[int, str, str]] = [
    (90, "A+", "Mükemmel"),
    (80, "A", "Çok iyi"),
    (65, "B", "İyi"),
    (50, "C", "Orta"),
    (35, "D", "Zayıf"),
    (0, "F", "Kritik"),
]

MAX_POINTS = sum(c[2] for c in CATEGORIES)
_RISKY_LABELS = {"test", "dev", "staging", "stage", "uat", "preprod", "demo", "beta", "qa"}
_LABEL_RE = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")


class ScanError(ValueError):
    """Kullanıcıya gösterilebilir tarama hatası (geçersiz alan adı, iç ağ vb.)."""


# --------------------------------------------------------------------------- #
# Alan adı doğrulama ve SSRF koruması
# --------------------------------------------------------------------------- #

def normalize_domain(raw: str) -> str:
    """Girdiyi güvenli, ASCII (punycode) bir ana makine adına dönüştürür."""
    if not raw or not raw.strip():
        raise ScanError("Tarama için bir alan adı girin.")
    value = raw.strip()
    if "://" not in value:
        value = "http://" + value
    try:
        host = (urlparse(value).hostname or "").lower().rstrip(".")
    except ValueError as exc:  # pragma: no cover - urlparse nadiren fırlatır
        raise ScanError("Geçersiz alan adı biçimi.") from exc

    if host.startswith("www."):
        host = host[4:]
    if not host:
        raise ScanError("Geçerli bir alan adı girin (örn. ornek.com).")
    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
        raise ScanError("IP adresleri taranamaz, lütfen bir alan adı girin.")
    if host in {"localhost", "localhost.localdomain"} or host.endswith(
        (".local", ".internal", ".localdomain", ".home", ".lan")
    ):
        raise ScanError("Yerel ağ adresleri taranamaz.")

    try:
        ascii_host = host.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ScanError("Alan adı uluslararası karakterler açısından geçersiz.") from exc

    if len(ascii_host) > 253 or "." not in ascii_host:
        raise ScanError("Geçerli bir alan adı girin (örn. ornek.com).")
    if not all(_LABEL_RE.match(label) for label in ascii_host.split(".")):
        raise ScanError("Alan adı geçersiz karakterler içeriyor.")
    tld = ascii_host.rsplit(".", 1)[-1]
    if tld.isdigit() or len(tld) < 2:
        raise ScanError("Geçerli bir üst düzey alan adı (TLD) bulunamadı.")
    return ascii_host


def assert_public_ips(ips: list[str]) -> None:
    """Çözümlenen adreslerden herhangi biri özel/iç ağ ise taramayı reddeder."""
    if not ips:
        raise ScanError("Alan adı hiçbir IP adresine çözümlenemedi.")
    for ip in ips:
        try:
            [addr] = [ipaddress.ip_address(ip)]
        except ValueError as exc:
            raise ScanError(f"Geçersiz IP adresi: {ip}") from exc
        if addr.is_multicast or addr.is_unspecified or not addr.is_global:
            raise ScanError(
                "Bu alan adı özel, yerel veya ayrılmış bir IP adresine çözümleniyor; "
                "güvenlik nedeniyle taranamaz."
            )


# --------------------------------------------------------------------------- #
# DNS katmanı
# --------------------------------------------------------------------------- #

def _resolver(nameservers: list[str] | None = None) -> dns.resolver.Resolver:
    if nameservers:
        resolver = dns.resolver.Resolver(configure=False)
        resolver.nameservers = nameservers
    else:
        resolver = dns.resolver.Resolver(configure=True)
    resolver.timeout = 3.0
    resolver.lifetime = 5.0
    try:
        # DNSSEC doğrulama sonuçlarını (AD bayrağı) görebilmek için DO biti.
        resolver.use_edns(edns=0, payload=1232, ednsflags=dns.flags.DO)
    except Exception:  # pragma: no cover - bazı çözümleyiciler EDNS'i reddeder
        pass
    return resolver


def dns_query(name: str, rdtype: str) -> tuple[list[Any], Any | None]:
    """Sistem DNS'i başarısız olursa genel çözümleyicilere düşer."""
    for nameservers in (None, ["1.1.1.1", "8.8.8.8"]):
        try:
            resolver = _resolver(nameservers)
            answer = resolver.resolve(name, rdtype, raise_on_no_answer=False)
            records = list(answer.rrset) if answer.rrset is not None else []
            return records, answer.response
        except dns.resolver.NXDOMAIN:
            return [], None
        except (
            dns.exception.Timeout,
            dns.resolver.NoNameservers,
            dns.resolver.NoAnswer,
            dns.exception.DNSException,
            OSError,
        ):
            continue
    return [], None


def resolve_ips(host: str) -> list[str]:
    ips: set[str] = set()
    for rdtype in ("A", "AAAA"):
        records, _ = dns_query(host, rdtype)
        for record in records:
            ips.add(str(record))
    if not ips:
        try:
            for info in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM):
                ips.add(info[4][0])
        except OSError:
            pass
    if not ips:
        raise ScanError("Alan adı çözümlenemedi. Adresi yazım hatası açısından kontrol edin.")
    return sorted(ips)


def _dnskey_validated(domain: str, response: Any | None) -> bool:
    """DNSKEY mevcutsa DNSSEC doğrulamasını (AD bayrağı) teyit eder."""
    if not response:
        return False
    if getattr(response, "flags", 0) & dns.flags.AD:
        return True
    # Yerel çözümleyici doğrulama yapmıyorsa genel doğrulayıcıya sor.
    try:
        resolver = _resolver(["1.1.1.1", "8.8.8.8"])
        answer = resolver.resolve(domain, "DNSKEY", raise_on_no_answer=False)
        if answer.rrset is not None and answer.response is not None:
            return bool(answer.response.flags & dns.flags.AD)
    except (dns.exception.DNSException, OSError):
        pass
    return False


def _txt_records(host: str) -> list[str]:
    records, _ = dns_query(host, "TXT")
    values: list[str] = []
    for record in records:
        try:
            values.append(b"".join(record.strings).decode("utf-8", "replace"))
        except AttributeError:  # pragma: no cover - eski dnspython biçimi
            values.append(str(record).strip('"'))
    return values


# --------------------------------------------------------------------------- #
# TLS katmanı
# --------------------------------------------------------------------------- #

def _open_tcp(ips: list[str], port: int = 443, timeout: float = 6.0) -> socket.socket:
    last_error: OSError | None = None
    for ip in ips:
        try:
            return socket.create_connection((ip, port), timeout=timeout)
        except OSError as exc:
            last_error = exc
    raise ScanError(f"HTTPS bağlantısı kurulamadı: {last_error}")


def _handshake(host: str, ips: list[str], context: ssl.SSLContext) -> ssl.SSLSocket:
    raw = _open_tcp(ips)
    try:
        return context.wrap_socket(raw, server_hostname=host)
    except Exception:
        raw.close()
        raise


def _tls_probe(host: str, ips: list[str]) -> dict[str, Any]:
    result: dict[str, Any] = {
        "https": False,
        "verified": False,
        "protocols": {},
        "not_after": None,
        "days_left": None,
        "issuer": None,
        "subject": None,
        "served_host": host,
        "error": None,
    }

    # 1) Zincir + ana makine doğrulaması (geçici ağ hatasına karşı 2 deneme)
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            context = ssl.create_default_context()
            with _handshake(host, ips, context) as tls:
                cert = tls.getpeercert() or {}
                result["https"] = True
                result["verified"] = True
                result["protocols"][tls.version() or "unknown"] = True
                result["served_host"] = host
                _apply_cert(result, cert)
            last_error = None
            break
        except ssl.SSLCertVerificationError as exc:
            last_error = exc
            break
        except (ssl.SSLError, OSError, ScanError) as exc:
            last_error = exc
            if attempt == 0:
                time.sleep(0.2)
    if last_error is not None:
        result["error"] = f"{type(last_error).__name__}: {last_error}"

    # 2) Doğrulama başarısızsa sertifika bilgisini doğrulamasız al
    if result["not_after"] is None:
        try:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            with _handshake(host, ips, context) as tls:
                result["https"] = True
                result["served_host"] = host
                _apply_cert(result, tls.getpeercert() or {}, unverified=True)
        except (ssl.SSLError, OSError, ScanError):
            pass

    # 3) Protokol sürümleri (yalnızca HTTPS açıksa)
    if result["https"]:
        versions = [
            ("TLSv1.0", ssl.TLSVersion.TLSv1),
            ("TLSv1.1", ssl.TLSVersion.TLSv1_1),
            ("TLSv1.2", ssl.TLSVersion.TLSv1_2),
            ("TLSv1.3", ssl.TLSVersion.TLSv1_3),
        ]
        for label, version in versions:
            result["protocols"][label] = _supports_version(host, ips, version)

    return result


def _apply_cert(
    result: dict[str, Any], cert: dict[str, Any], *, unverified: bool = False
) -> None:
    not_after = cert.get("notAfter")
    if not not_after:
        return
    try:
        expires = dt.datetime.fromtimestamp(
            ssl.cert_time_to_seconds(not_after), tz=dt.timezone.utc
        )
    except (ValueError, OverflowError):
        return
    now = dt.datetime.now(dt.timezone.utc)
    result["not_after"] = expires.isoformat(timespec="seconds")
    result["days_left"] = int((expires - now).total_seconds() // 86400)
    issuer = cert.get("issuer") or ()
    subject = cert.get("subject") or ()
    result["issuer"] = _name_dict(issuer).get("organizationName") or _name_dict(issuer).get(
        "commonName"
    )
    result["subject"] = _name_dict(subject).get("commonName")
    if unverified:
        result["verified"] = False


def _name_dict(parts: Any) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in parts or ():
        for key, value in item:
            out[key] = value
    return out


def _supports_version(host: str, ips: list[str], version: ssl.TLSVersion) -> bool:
    for attempt in range(2):
        try:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            context.minimum_version = version
            context.maximum_version = version
            try:
                context.set_ciphers("DEFAULT:@SECLEVEL=0")
            except ssl.SSLError:  # pragma: no cover - OpenSSL sürümüne bağlı
                pass
            with _handshake(host, ips, context):
                return True
        except (ssl.SSLError, OSError, ScanError, ValueError):
            if attempt == 0:
                time.sleep(0.15)
    return False


# --------------------------------------------------------------------------- #
# HTTP katmanı (SSRF kontrollü, sınırlı yönlendirme)
# --------------------------------------------------------------------------- #

def _peer_is_public(response: httpx.Response) -> bool:
    """DNS rebinding'e karşı gerçekten bağlanılan IP'yi doğrular."""
    stream = response.extensions.get("network_stream") if response.extensions else None
    if stream is None:
        return True
    try:
        peer = stream.get_extra_info("server_addr")
    except Exception:  # pragma: no cover - httpcore sürümüne bağlı
        return True
    if not peer:
        return True
    ip = str(peer[0]) if isinstance(peer, (tuple, list)) else str(peer)
    try:
        assert_public_ips([ip])
        return True
    except ScanError:
        return False


def _http_request(
    url: str, *, read_body: bool = False, max_hops: int = 4
) -> dict[str, Any] | None:
    current = url
    try:
        with httpx.Client(
            timeout=httpx.Timeout(8.0, connect=6.0),
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
                "Accept-Language": "tr,en;q=0.8",
            },
            follow_redirects=False,
        ) as client:
            for _ in range(max_hops):
                parsed = urlparse(current)
                if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                    return None
                assert_public_ips(resolve_ips(parsed.hostname))

                if read_body:
                    with client.stream("GET", current) as response:
                        if not _peer_is_public(response):
                            return None
                        body = b""
                        for chunk in response.iter_bytes():
                            body += chunk
                            if len(body) > 32768:
                                break
                        return {
                            "status": response.status_code,
                            "headers": _lower_headers(response.headers),
                            "final_url": str(response.url),
                            "body": body.decode("utf-8", "replace"),
                        }

                with client.stream("GET", current) as response:
                    if not _peer_is_public(response):
                        return None
                    location = response.headers.get("location")
                    if response.status_code in (301, 302, 303, 307, 308) and location:
                        current = urljoin(current, location)
                        continue
                    return {
                        "status": response.status_code,
                        "headers": _lower_headers(response.headers),
                        "final_url": str(response.url),
                    }
    except (httpx.HTTPError, OSError, ScanError, ValueError):
        return None
    return None


def _lower_headers(headers: httpx.Headers) -> dict[str, str]:
    out: dict[str, str] = {}
    for key, value in headers.multi_items():
        out.setdefault(key.lower(), value)
    return out


def _http_probe(domain: str) -> dict[str, Any] | None:
    """https:// önceliğiyle ana makineyi dener, gerekirse www'ya düşer."""
    hosts = [domain]
    if not domain.startswith("www."):
        hosts.append("www." + domain)
    for host in hosts:
        for scheme in ("https", "http"):
            attempts = 2 if scheme == "https" else 1
            for attempt in range(attempts):
                response = _http_request(f"{scheme}://{host}/")
                if response is not None:
                    response["scheme"] = scheme
                    response["host"] = host
                    return response
                if attempt < attempts - 1:
                    time.sleep(0.2)
    return None


def _security_txt(domain: str, primary_scheme: str | None) -> dict[str, Any]:
    schemes = ["https"] if primary_scheme == "https" else ["https", "http"]
    paths = ["/.well-known/security.txt", "/security.txt"]
    for scheme in schemes:
        for path in paths:
            response = _http_request(f"{scheme}://{domain}{path}", read_body=True)
            if response and response["status"] == 200:
                body = response["body"]
                if re.search(r"(?im)^\s*contact\s*:", body):
                    contact = re.search(r"(?im)^\s*contact\s*:\s*(.+)$", body)
                    return {
                        "found": True,
                        "url": f"{scheme}://{domain}{path}",
                        "contact": (contact.group(1).strip()[:160] if contact else None),
                    }
    return {"found": False, "url": None, "contact": None}


# --------------------------------------------------------------------------- #
# Certificate Transparency (crt.sh)
# --------------------------------------------------------------------------- #

def _ct_probe(domain: str) -> dict[str, Any]:
    url = f"https://crt.sh/?q=%25.{quote(domain)}&output=json"
    records: Any = None
    for attempt in range(2):
        try:
            response = httpx.get(
                url,
                timeout=httpx.Timeout(10.0, connect=5.0),
                headers={"User-Agent": USER_AGENT},
            )
            if response.status_code == 200:
                records = response.json()
                break
            if response.status_code < 500:
                return {"available": False}
        except (httpx.HTTPError, ValueError, OSError):
            pass
        if attempt == 0:
            time.sleep(0.6)
    if not isinstance(records, list):
        return {"available": False}

    names: set[str] = set()
    for entry in records[:1500]:
        for raw_name in str(entry.get("name_value", "")).splitlines():
            name = raw_name.strip().lower().lstrip("*.").rstrip(".")
            if name.endswith("." + domain) or name == domain:
                names.add(name)

    subdomains = {name for name in names if name != domain}
    risky = sorted(
        name for name in subdomains if _RISKY_LABELS & set(name.split("."))
    )
    return {
        "available": True,
        "certificates": len(records),
        "subdomains": len(subdomains),
        "risky": risky[:12],
        "risky_count": len(risky),
        "samples": sorted(subdomains)[:12],
    }


# --------------------------------------------------------------------------- #
# Yardımcılar
# --------------------------------------------------------------------------- #

def _check(
    check_id: str,
    title: str,
    status: str,
    points: float,
    max_points: int,
    detail: str,
    evidence: str | None = None,
) -> dict[str, Any]:
    return {
        "id": check_id,
        "title": title,
        "status": status,  # pass | warn | fail | info
        "points": int(round(points)),
        "max_points": max_points,
        "detail": detail,
        "evidence": evidence,
    }


def _grade(score: int) -> tuple[str, str]:
    for threshold, letter, label in GRADE_BANDS:
        if score >= threshold:
            return letter, label
    return "F", "Kritik"


# --------------------------------------------------------------------------- #
# Ana tarama
# --------------------------------------------------------------------------- #

def scan_domain(raw_domain: str, *, include_ct: bool = True) -> dict[str, Any]:
    started = time.perf_counter()
    domain = normalize_domain(raw_domain)

    # Bazı kurumlar kök alan adında A kaydı tutmaz; yalnızca www yayınlarlar.
    # DNS kontrolleri her zaman kök alan adı üzerinden yapılır, bağlantı
    # kontrolleri ise çözümlenebilen ana makine üzerinden yürütülür.
    connect_host = domain
    try:
        ips = resolve_ips(domain)
    except ScanError:
        if domain.startswith("www."):
            raise
        connect_host = "www." + domain
        ips = resolve_ips(connect_host)
    assert_public_ips(ips)

    # --- E-posta / DNS kayıtları ------------------------------------------
    txt_values = _txt_records(domain)
    spf_records = [v for v in txt_values if v.strip().lower().startswith("v=spf1")]

    dmarc_records, _ = dns_query(f"_dmarc.{domain}", "TXT")
    dmarc_values: list[str] = []
    for record in dmarc_records:
        try:
            dmarc_values.append(b"".join(record.strings).decode("utf-8", "replace"))
        except AttributeError:  # pragma: no cover
            dmarc_values.append(str(record).strip('"'))
    dmarc_value = next(
        (v for v in dmarc_values if v.strip().lower().startswith("v=dmarc1")), None
    )

    caa_records, _ = dns_query(domain, "CAA")
    dnskey_records, dnskey_response = dns_query(domain, "DNSKEY")
    dnssec_ad = bool(dnskey_records) and _dnskey_validated(domain, dnskey_response)

    email_checks: list[dict[str, Any]] = []

    # SPF
    if not spf_records:
        email_checks.append(
            _check(
                "spf", "SPF Kaydı", "fail", 0, 10,
                "TXT kayıtlarında SPF tanımı bulunamadı. Alan adınız e-posta "
                "sahteciliğine (spoofing) açık.",
            )
        )
    elif len(spf_records) > 1:
        email_checks.append(
            _check(
                "spf", "SPF Kaydı", "warn", 4, 10,
                f"{len(spf_records)} ayrı SPF kaydı var. Birden fazla SPF kaydı "
                "SPF'yi geçersiz kılar (permerror).",
                evidence=" | ".join(spf_records[:3]),
            )
        )
    else:
        spf = spf_records[0].strip()
        lowered = spf.lower()
        if re.search(r"(^|\s)\+all(\s|$)", lowered):
            status, points, note = "fail", 1, "SPF '+all' ile bitiyor; bu, her sunucunun sizin adınıza e-posta gönderebileceği anlamına gelir."
        elif re.search(r"(^|\s)-all(\s|$)", lowered):
            status, points, note = "pass", 10, "SPF '-all' ile sıkı bir şekilde kapatılmış."
        elif re.search(r"(^|\s)~all(\s|$)", lowered):
            status, points, note = "warn", 8, "SPF '~all' (soft fail) kullanıyor; ' -all' daha güçlüdür."
        elif re.search(r"(^|\s)\?all(\s|$)", lowered):
            status, points, note = "warn", 5, "SPF '?all' (neutral) etkisizdir; politika net değil."
        else:
            status, points, note = "warn", 6, "SPF kaydı var ancak 'all' mekanizması tanımlanmamış."
        email_checks.append(
            _check("spf", "SPF Kaydı", status, points, 10, note, evidence=spf[:300])
        )

    # DMARC
    if not dmarc_value:
        email_checks.append(
            _check(
                "dmarc", "DMARC Politikası", "fail", 0, 15,
                "_dmarc alt alan adında DMARC kaydı yok. Alıcı sunuculara marka "
                "taklitçiliğini nasıl ele alacakları söylenmiyor.",
            )
        )
    else:
        policy = re.search(r"(?i)\bp\s*=\s*(none|quarantine|reject)", dmarc_value)
        pct = re.search(r"(?i)\bpct\s*=\s*(\d+)", dmarc_value)
        pct_value = int(pct.group(1)) if pct else 100
        policy_value = policy.group(1).lower() if policy else "none"
        if policy_value == "reject":
            status, points = "pass", 15
            note = "DMARC 'p=reject' ile en güçlü korumayı sağlıyor."
        elif policy_value == "quarantine":
            status, points = "pass", 11
            note = "DMARC 'p=quarantine' ile şüpheli e-postaları karantinaya alıyor. 'p=reject' daha güçlüdür."
        else:
            status, points = "warn", 4
            note = "DMARC izleme modunda (p=none); kayıt raporlama sağlıyor ama saldırıları engellemiyor."
        if pct_value < 100:
            points = max(0, points - 2)
            note += f" Ayrıca pct={pct_value}; politika tüm trafiğe uygulanmıyor."
            status = "warn" if status == "pass" else status
        email_checks.append(
            _check(
                "dmarc", "DMARC Politikası", status, points, 15, note,
                evidence=dmarc_value[:300],
            )
        )

    # CAA
    if caa_records:
        def _as_text(value: Any) -> str:
            return value.decode("utf-8", "replace") if isinstance(value, bytes) else str(value)

        tags = sorted({_as_text(getattr(r, "tag", "?")) for r in caa_records})
        email_checks.append(
            _check(
                "caa", "CAA Kaydı", "pass", 5, 5,
                f"CAA kaydı mevcut ({', '.join(tags)}); yalnızca yetkili sertifika "
                "otoriteleri sertifika basabilir.",
                evidence="; ".join(str(r) for r in caa_records[:5]),
            )
        )
    else:
        email_checks.append(
            _check(
                "caa", "CAA Kaydı", "fail", 0, 5,
                "CAA kaydı yok. Herhangi bir sertifika otoritesi alan adınıza "
                "sertifika basabilir.",
            )
        )

    # DNSSEC
    if dnskey_records:
        if dnssec_ad:
            email_checks.append(
                _check(
                    "dnssec", "DNSSEC İmzası", "pass", 5, 5,
                    "DNSSEC imzalı ve çözümleyici tarafından doğrulanıyor (AD).",
                )
            )
        else:
            email_checks.append(
                _check(
                    "dnssec", "DNSSEC İmzası", "warn", 4, 5,
                    "DNSKEY kaydı var ancak çözümleyici doğrulama (AD) bayrağı "
                    "dönmedi. Zinciri kontrol edin.",
                )
            )
    else:
        email_checks.append(
            _check(
                "dnssec", "DNSSEC İmzası", "fail", 0, 5,
                "DNSSEC imzası bulunamadı; DNS yanıtları zehirlenmeye açık.",
            )
        )

    # --- TLS ---------------------------------------------------------------
    tls = _tls_probe(connect_host, ips)
    tls_checks: list[dict[str, Any]] = []
    protocols = tls["protocols"]
    https_ok = bool(tls["https"])

    days_left = tls.get("days_left")
    if not https_ok:
        tls_checks.append(
            _check(
                "tls_cert", "Sertifika Geçerliliği", "fail", 0, 10,
                "HTTPS bağlantısı kurulamadı; sertifika doğrulanamadı.",
            )
        )
    elif not tls["verified"]:
        tls_checks.append(
            _check(
                "tls_cert", "Sertifika Geçerliliği", "fail", 0, 10,
                "TLS el sıkışması yapıldı ancak sertifika zinciri veya ana makine "
                "adı doğrulanamadı (güvenilmeyen/süresi geçmiş sertifika).",
                evidence=tls.get("error"),
            )
        )
    elif days_left is not None and days_left > 15:
        tls_checks.append(
            _check(
                "tls_cert", "Sertifika Geçerliliği", "pass", 10, 10,
                f"Sertifika zinciri güvenilir ve {days_left} gün geçerli.",
                evidence=f"Bitiş: {tls.get('not_after')} · Veren: {tls.get('issuer')}",
            )
        )
    elif days_left is not None and days_left > 0:
        tls_checks.append(
            _check(
                "tls_cert", "Sertifika Geçerliliği", "warn", 6, 10,
                f"Sertifikanın süresi {days_left} gün içinde doluyor; hemen yenileyin.",
                evidence=f"Bitiş: {tls.get('not_after')}",
            )
        )
    else:
        tls_checks.append(
            _check(
                "tls_cert", "Sertifika Geçerliliği", "fail", 0, 10,
                "Sertifikanın süresi dolmuş görünüyor.",
                evidence=f"Bitiş: {tls.get('not_after')}",
            )
        )

    tls12 = bool(protocols.get("TLSv1.2"))
    tls13 = bool(protocols.get("TLSv1.3"))
    legacy = bool(protocols.get("TLSv1.0") or protocols.get("TLSv1.1"))
    supported_text = ", ".join(
        name for name in ("TLSv1.0", "TLSv1.1", "TLSv1.2", "TLSv1.3")
        if protocols.get(name)
    ) or "yok"

    if not https_ok:
        proto_status, proto_points = "fail", 0
        proto_note = "HTTPS kapalı olduğu için TLS sürümü değerlendirilemedi."
    elif tls12 and tls13 and not legacy:
        proto_status, proto_points = "pass", 15
        proto_note = "Yalnızca TLS 1.2 ve TLS 1.3 kabul ediliyor; eski sürümler kapalı."
    elif tls13 and not tls12 and not legacy:
        proto_status, proto_points = "warn", 12
        proto_note = "Yalnızca TLS 1.3 açık; eski istemciler bağlanamayabilir."
    elif tls12 and not tls13 and not legacy:
        proto_status, proto_points = "warn", 10
        proto_note = "TLS 1.2 desteği var ancak TLS 1.3 henüz açık değil."
    elif tls12 and tls13 and legacy:
        proto_status, proto_points = "warn", 7
        proto_note = "Modern TLS sürümleri açık, ancak güvensiz TLS 1.0/1.1 hâlâ kabul ediliyor."
    elif tls12 and legacy:
        proto_status, proto_points = "fail", 4
        proto_note = "TLS 1.2 var fakat TLS 1.3 kapalı ve güvensiz TLS 1.0/1.1 hâlâ açık."
    elif legacy:
        proto_status, proto_points = "fail", 0
        proto_note = "Yalnızca eski ve güvensiz TLS sürümleri destekleniyor."
    else:
        proto_status, proto_points = "fail", 0
        proto_note = "Desteklenen TLS sürümü tespit edilemedi."

    tls_checks.append(
        _check(
            "tls_protocols", "TLS Protokol Sürümleri", proto_status,
            proto_points, 15, proto_note, evidence=f"Desteklenen: {supported_text}",
        )
    )

    # --- HTTP güvenlik başlıkları ------------------------------------------
    http = _http_probe(connect_host)
    headers: dict[str, str] = (http or {}).get("headers", {})
    header_checks: list[dict[str, Any]] = []

    if http is None:
        header_note = "HTTP yanıtı alınamadı; güvenlik başlıkları değerlendirilemedi."
        for check_id, title, maximum in (
            ("hsts", "HSTS (Strict-Transport-Security)", 8),
            ("csp", "Content-Security-Policy (CSP)", 7),
            ("frame", "Clickjacking Koruması", 5),
            ("nosniff_referrer", "MIME Sniffing ve Referrer Politikası", 5),
        ):
            header_checks.append(_check(check_id, title, "fail", 0, maximum, header_note))
    else:
        hsts = headers.get("strict-transport-security")
        if not hsts:
            header_checks.append(
                _check(
                    "hsts", "HSTS (Strict-Transport-Security)", "fail", 0, 8,
                    "HSTS başlığı yok; tarayıcı HTTPS'e zorlanmıyor ve downgrade "
                    "saldırılarına zemin hazırlanıyor.",
                )
            )
        else:
            max_age = re.search(r"(?i)max-age\s*=\s*(\d+)", hsts)
            age = int(max_age.group(1)) if max_age else 0
            subs = "includeSubDomains" in hsts
            if age >= 15_552_000:
                points, status = 8, "pass"
            elif age >= 43_200:
                points, status = 6, "warn"
            elif age > 0:
                points, status = 3, "warn"
            else:
                points, status = 1, "warn"
            note = f"HSTS aktif (max-age={age}{', includeSubDomains' if subs else ''})."
            if age < 15_552_000:
                note += " Önerilen süre en az 180 gündür."
            header_checks.append(
                _check("hsts", "HSTS (Strict-Transport-Security)", status, points, 8,
                       note, evidence=hsts[:200])
            )

        csp = headers.get("content-security-policy")
        if not csp:
            header_checks.append(
                _check(
                    "csp", "Content-Security-Policy (CSP)", "fail", 0, 7,
                    "CSP başlığı yok; XSS ve kaynak enjeksiyonuna karşı tarayıcı "
                    "seviyesinde bir kısıtlama tanımlanmamış.",
                )
            )
        else:
            weak = "unsafe-inline" in csp or "unsafe-eval" in csp
            header_checks.append(
                _check(
                    "csp", "Content-Security-Policy (CSP)", "warn" if weak else "pass",
                    4 if weak else 7, 7,
                    "CSP tanımlı ancak 'unsafe-inline'/'unsafe-eval' içeriyor."
                    if weak else "CSP tanımlı ve kaynakları kısıtlıyor.",
                    evidence=csp[:240],
                )
            )

        xfo = (headers.get("x-frame-options") or "").strip().lower()
        csp_fa = re.search(r"(?i)frame-ancestors\s+([^;]+)", csp or "")
        csp_fa_value = csp_fa.group(1).strip().lower() if csp_fa else ""
        if xfo == "deny" or csp_fa_value.startswith("'none'"):
            frame_status, frame_points = "pass", 5
            frame_note = "Sayfa iframe içine gömülmeye kapalı (DENY / frame-ancestors 'none')."
        elif xfo == "sameorigin" or "'self'" in csp_fa_value:
            frame_status, frame_points = "pass", 4
            frame_note = "Clickjacking koruması aynı kaynağa izin verecek şekilde aktif."
        elif xfo or csp_fa_value:
            frame_status, frame_points = "warn", 2
            frame_note = "Clickjacking başlığı var ancak zayıf veya eski biçimde tanımlı."
        else:
            frame_status, frame_points = "fail", 0
            frame_note = "X-Frame-Options veya CSP frame-ancestors tanımlı değil; clickjacking riski var."
        header_checks.append(
            _check("frame", "Clickjacking Koruması", frame_status, frame_points, 5,
                   frame_note, evidence=xfo or csp_fa_value or None)
        )

        nosniff = (headers.get("x-content-type-options") or "").lower().strip()
        referrer = (headers.get("referrer-policy") or "").lower().strip()
        bits = 0
        notes: list[str] = []
        if "nosniff" in nosniff:
            bits += 3
            notes.append("X-Content-Type-Options: nosniff aktif")
        else:
            notes.append("X-Content-Type-Options eksik")
        safe_referrer = {
            "no-referrer", "no-referrer-when-downgrade", "origin",
            "origin-when-cross-origin", "same-origin", "strict-origin",
            "strict-origin-when-cross-origin",
        }
        if referrer in safe_referrer:
            bits += 2
            notes.append(f"Referrer-Policy: {referrer}")
        elif referrer:
            bits += 1
            notes.append(f"Referrer-Policy '{referrer}' zayıf/geçersiz")
        else:
            notes.append("Referrer-Policy eksik")
        ns_status = "pass" if bits == 5 else ("warn" if bits > 0 else "fail")
        header_checks.append(
            _check("nosniff_referrer", "MIME Sniffing ve Referrer Politikası",
                   ns_status, bits, 5, "; ".join(notes) + ".")
        )

    # --- Pasif yüzey / bilgi ifşası ----------------------------------------
    surface_checks: list[dict[str, Any]] = []

    server = headers.get("server", "")
    powered = headers.get("x-powered-by", "")
    version_re = re.compile(r"\d+(\.\d+)+")
    leak = bool(version_re.search(server) or powered)
    if not headers:
        surface_checks.append(
            _check(
                "server_leak", "Sürüm Bilgisi Sızıntısı", "fail", 0, 5,
                "Sunucu yanıtı alınamadığı için başlıklar denetlenemedi.",
            )
        )
    elif leak:
        evidence = " · ".join(filter(None, [server, powered]))
        surface_checks.append(
            _check(
                "server_leak", "Sürüm Bilgisi Sızıntısı", "fail", 0, 5,
                "Sunucu yanıtı sürüm bilgisi sızdırıyor; saldırganlar bilinen "
                "zafiyetleri doğrudan hedefleyebilir.",
                evidence=evidence[:200],
            )
        )
    elif server:
        surface_checks.append(
            _check(
                "server_leak", "Sürüm Bilgisi Sızıntısı", "warn", 3, 5,
                f"Sunucu kimliği açıklanıyor ({server}) ancak sürüm numarası yok.",
                evidence=server[:120],
            )
        )
    else:
        surface_checks.append(
            _check(
                "server_leak", "Sürüm Bilgisi Sızıntısı", "pass", 5, 5,
                "Sunucu ve teknoloji sürümü başlıklarda ifşa edilmiyor.",
            )
        )

    security_txt = _security_txt(connect_host, (http or {}).get("scheme"))
    if security_txt["found"]:
        surface_checks.append(
            _check(
                "security_txt", "security.txt Standardı", "pass", 5, 5,
                "security.txt bulundu; güvenlik araştırmacıları için iletişim "
                "kanalı tanımlı.",
                evidence=security_txt["contact"] or security_txt["url"],
            )
        )
    else:
        surface_checks.append(
            _check(
                "security_txt", "security.txt Standardı", "fail", 0, 5,
                "/.well-known/security.txt bulunamadı; güvenlik bildirimleri için "
                "standart bir kanal yok.",
            )
        )

    ct = _ct_probe(domain) if include_ct else {"available": False}
    if not ct.get("available"):
        surface_checks.append(
            _check(
                "ct_subdomains", "CT Alt Alan Adı Özeti", "info", 5, 5,
                "Certificate Transparency verisi alınamadı; bu kontrol bu taramada "
                "atlandı (ceza uygulanmadı).",
            )
        )
    else:
        risky_count = int(ct.get("risky_count", 0))
        total_subs = int(ct.get("subdomains", 0))
        if risky_count == 0:
            ct_status, ct_points = "pass", 5
            ct_note = (
                f"CT kayıtlarında {total_subs} alt alan adı görülüyor; test/geliştirme "
                "kalıbı tespit edilmedi."
            )
        elif risky_count <= 2:
            ct_status, ct_points = "warn", 3
            ct_note = (
                f"{risky_count} adet test/geliştirme benzeri alt alan adı "
                "sertifikalandırılmış: " + ", ".join(ct.get("risky", [])[:4])
            )
        else:
            ct_status, ct_points = "fail", 1
            ct_note = (
                f"{risky_count} adet test/geliştirme benzeri alt alan adı açıkta. "
                "Unutulmuş ortamlar saldırı yüzeyini büyütür: "
                + ", ".join(ct.get("risky", [])[:4])
            )
        surface_checks.append(
            _check("ct_subdomains", "CT Alt Alan Adı Özeti", ct_status, ct_points, 5, ct_note)
        )

    # --- Kategori ve puan birleştirme --------------------------------------
    grouped = {
        "email": email_checks,
        "tls": tls_checks,
        "headers": header_checks,
        "surface": surface_checks,
    }
    categories = []
    all_checks: list[dict[str, Any]] = []
    for key, title, maximum, description in CATEGORIES:
        checks = grouped[key]
        category_score = sum(c["points"] for c in checks)
        categories.append(
            {
                "key": key,
                "title": title,
                "description": description,
                "score": category_score,
                "max_points": maximum,
                "checks": checks,
            }
        )
        all_checks.extend(checks)

    score = max(0, min(MAX_POINTS, sum(c["points"] for c in all_checks)))
    grade, grade_label = _grade(score)
    summary = {
        "passed": sum(1 for c in all_checks if c["status"] == "pass"),
        "warnings": sum(1 for c in all_checks if c["status"] == "warn"),
        "failed": sum(1 for c in all_checks if c["status"] == "fail"),
        "info": sum(1 for c in all_checks if c["status"] == "info"),
        "checks": len(all_checks),
    }

    result: dict[str, Any] = {
        "domain": domain,
        "scanned_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "duration_ms": int((time.perf_counter() - started) * 1000),
        "score": score,
        "max_score": MAX_POINTS,
        "grade": grade,
        "grade_label": grade_label,
        "categories": categories,
        "checks": all_checks,
        "summary": summary,
        "ips": ips,
        "http": {
            "reachable": http is not None,
            "scheme": (http or {}).get("scheme"),
            "status": (http or {}).get("status"),
            "final_url": (http or {}).get("final_url"),
        },
        "tls": {
            "https": https_ok,
            "verified": bool(tls.get("verified")),
            "protocols": [k for k, v in tls["protocols"].items() if v],
            "not_after": tls.get("not_after"),
            "days_left": tls.get("days_left"),
            "issuer": tls.get("issuer"),
        },
        "ct": {
            k: ct.get(k)
            for k in ("available", "certificates", "subdomains", "risky_count", "risky")
        },
        "meta": {
            "spf": spf_records[:1] or None,
            "dmarc": dmarc_value,
            "caa": [str(r) for r in caa_records[:5]],
            "dnssec": bool(dnskey_records),
            "security_txt": security_txt,
            "connect_host": connect_host,
            "scanner_version": "1.0.0",
        },
    }
    result["recipes"] = build_recipes(result)
    return result
