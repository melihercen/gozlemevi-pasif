"""Eksik kontroller için alan adına özel, kopyala-yapıştır çözüm reçeteleri."""

from __future__ import annotations

from typing import Any

DOCS = {
    "spf": "https://datatracker.ietf.org/doc/html/rfc7208",
    "dmarc": "https://datatracker.ietf.org/doc/html/rfc7489",
    "caa": "https://datatracker.ietf.org/doc/html/rfc8659",
    "dnssec": "https://www.icann.org/resources/pages/dnssec-what-is-it-why-important-2019-03-05-en",
    "tls_cert": "https://letsencrypt.org/tr/",
    "tls_protocols": "https://datatracker.ietf.org/doc/html/rfc8446",
    "hsts": "https://developer.mozilla.org/tr/docs/Web/HTTP/Headers/Strict-Transport-Security",
    "csp": "https://developer.mozilla.org/tr/docs/Web/HTTP/CSP",
    "frame": "https://developer.mozilla.org/tr/docs/Web/HTTP/Headers/X-Frame-Options",
    "nosniff_referrer": "https://owasp.org/www-project-secure-headers/",
    "server_leak": "https://owasp.org/www-project-top-ten/",
    "security_txt": "https://securitytxt.org/",
    "ct_subdomains": "https://certificate.transparency.dev/",
}


def _recipe(
    check_id: str,
    title: str,
    summary: str,
    language: str,
    code: str,
) -> dict[str, Any]:
    return {
        "id": f"fix-{check_id}",
        "check_id": check_id,
        "title": title,
        "summary": summary,
        "language": language,
        "code": code,
        "docs": DOCS.get(check_id),
    }


def build_recipes(result: dict[str, Any]) -> list[dict[str, Any]]:
    domain = result.get("domain", "ornek.com")
    checks = {c["id"]: c for c in result.get("checks", [])}
    recipes: list[dict[str, Any]] = []

    def add(check_id: str, recipe: dict[str, Any]) -> None:
        check = checks.get(check_id)
        if check and check["status"] in {"fail", "warn"}:
            recipes.append(recipe)

    add(
        "spf",
        _recipe(
            "spf",
            "SPF kaydını yayınla",
            "DNS sağlayıcınızda bir TXT kaydı oluşturun. Aşağıdaki kayıt yalnızca "
            "kendi MX sunucularınıza izin verir; üçüncü taraf göndericiler "
            "(Google Workspace, Mailgun vb.) varsa ilgili include satırlarını ekleyin.",
            "dns",
            f'Ad:    @\nTür:   TXT\nDeğer: v=spf1 mx include:_spf.{domain} -all\nTTL:   3600',
        ),
    )

    add(
        "dmarc",
        _recipe(
            "dmarc",
            "DMARC politikasını sıkılaştır",
            "İzleme modundan (p=none) gerçek korumaya geçin. Önce raporları bir süre "
            "toplayıp, ardından p=quarantine → p=reject sırasıyla ilerlemeniz önerilir.",
            "dns",
            f'Ad:    _dmarc\nTür:   TXT\nDeğer: v=DMARC1; p=quarantine; pct=100; '
            f"rua=mailto:dmarc@{domain}; ruf=mailto:dmarc@{domain}; fo=1; adkim=s; aspf=s\n"
            "TTL:   3600\n\n"
            "# Raporları inceledikten sonra tam koruma için:\n"
            f"# v=DMARC1; p=reject; pct=100; rua=mailto:dmarc@{domain}",
        ),
    )

    add(
        "caa",
        _recipe(
            "caa",
            "CAA kaydı ile sertifika otoritelerini kısıtla",
            "Yalnızca kullandığınız sertifika otoritesine izin verin. Let's Encrypt "
            "kullanıyorsanız aşağıdaki kayıt yeterlidir.",
            "dns",
            f'Ad:    @\nTür:   CAA\nDeğer: 0 issue "letsencrypt.org"\n'
            f'Ad:    @\nTür:   CAA\nDeğer: 0 issuewild "letsencrypt.org"\n'
            f'Ad:    @\nTür:   CAA\nDeğer: 0 iodef "mailto:guvenlik@{domain}"',
        ),
    )

    add(
        "dnssec",
        _recipe(
            "dnssec",
            "DNSSEC imzalamayı etkinleştir",
            "DNSSEC, kayıtların yolda değiştirilmesini engeller. Adım sırası önemlidir: "
            "önce bölgeyi imzalayın, DS kaydını en son yayınlayın.",
            "text",
            f"1. DNS sağlayıcınızın panelinde {domain} bölgesi için DNSSEC'i açın.\n"
            "2. Sağlayıcının ürettiği DS kaydını (Key Tag, Algorithm, Digest) alın.\n"
            "3. Alan adı kayıt operatörünüzde (registrar) DS kaydını yayınlayın.\n"
            "4. Doğrulama: dig +dnssec " + domain + " ve https://dnsviz.net/",
        ),
    )

    add(
        "tls_cert",
        _recipe(
            "tls_cert",
            "Sertifikayı yenile ve otomatik yenilemeyi aç",
            "Süresi dolmak üzere olan veya güvenilmeyen sertifikalar tarayıcı uyarısına "
            "ve itibar kaybına yol açar. Let's Encrypt ile ücretsiz sertifika alabilirsiniz.",
            "shell",
            "sudo apt install certbot python3-certbot-nginx\n"
            f"sudo certbot --nginx -d {domain} -d www.{domain}\n"
            "sudo systemctl enable --now certbot.timer\n"
            "sudo certbot renew --dry-run",
        ),
    )

    add(
        "tls_protocols",
        _recipe(
            "tls_protocols",
            "Eski TLS sürümlerini kapat",
            "Yalnızca TLS 1.2 ve TLS 1.3 kabul edin, TLS 1.0/1.1'i kapatın. "
            "Aşağıdaki ayarlar Nginx içindir; Apache karşılığı yorumda verilmiştir.",
            "nginx",
            'ssl_protocols TLSv1.2 TLSv1.3;\n'
            'ssl_prefer_server_ciphers off;\n'
            'ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:'
            "ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384;\n"
            'ssl_session_cache shared:SSL:10m;\n'
            'ssl_session_timeout 1d;\n\n'
            "# Apache / httpd.conf karşılığı:\n"
            "# SSLProtocol -all +TLSv1.2 +TLSv1.3",
        ),
    )

    add(
        "hsts",
        _recipe(
            "hsts",
            "HSTS başlığını ekle",
            "Tarayıcıya yalnızca HTTPS üzerinden bağlanmasını söyleyin. "
            "Alt alan adlarını kapsamak için includeSubDomains kullanın.",
            "nginx",
            'add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;\n\n'
            "# Apache karşılığı:\n"
            '# Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains"',
        ),
    )

    add(
        "csp",
        _recipe(
            "csp",
            "Content-Security-Policy tanımla",
            "Aşağıdaki politika güvenli bir başlangıç noktasıdır. Satır içi script "
            "kullanıyorsanız nonce tabanlı yaklaşıma geçin; 'unsafe-inline'dan kaçının.",
            "nginx",
            "add_header Content-Security-Policy \"default-src 'self'; "
            "script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; font-src 'self' data:; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'self'; "
            "form-action 'self'; upgrade-insecure-requests\" always;",
        ),
    )

    add(
        "frame",
        _recipe(
            "frame",
            "Clickjacking korumasını aç",
            "Sayfanın başka bir site içinde iframe ile gömülmesini engelleyin. "
            "CSP frame-ancestors modern tarayıcılarda tercih edilen yöntemdir.",
            "nginx",
            'add_header X-Frame-Options "SAMEORIGIN" always;\n'
            "add_header Content-Security-Policy \"frame-ancestors 'self'\" always;\n\n"
            "# Tamamen kapatmak için: DENY / frame-ancestors 'none'",
        ),
    )

    add(
        "nosniff_referrer",
        _recipe(
            "nosniff_referrer",
            "MIME sniffing ve referrer başlıklarını ekle",
            "Tarayıcının içerik türünü tahmin etmesini engelleyin ve hassas URL "
            "bilgisinin dış sitelere sızmasını kısıtlayın.",
            "nginx",
            'add_header X-Content-Type-Options "nosniff" always;\n'
            'add_header Referrer-Policy "strict-origin-when-cross-origin" always;',
        ),
    )

    add(
        "server_leak",
        _recipe(
            "server_leak",
            "Sürüm bilgisini gizle",
            "Sunucu imzasındaki sürüm numaraları saldırganlara doğrudan hedef verir. "
            "Kimlik bilgisini kapatın veya sürümsüz hale getirin.",
            "nginx",
            "server_tokens off;\n\n"
            "# PHP kullanıyorsanız php.ini:\n"
            "# expose_php = Off\n\n"
            "# Apache:\n"
            "# ServerTokens Prod\n"
            "# ServerSignature Off",
        ),
    )

    add(
        "security_txt",
        _recipe(
            "security_txt",
            "security.txt yayınla",
            "Güvenlik araştırmacılarının size nasıl ulaşacağını standart biçimde "
            "tanımlayın. Dosyayı /.well-known/security.txt altında yayınlayın.",
            "text",
            f"Contact: mailto:guvenlik@{domain}\n"
            f"Expires: 2027-12-31T23:59:00.000Z\n"
            f"Canonical: https://{domain}/.well-known/security.txt\n"
            "Preferred-Languages: tr, en\n"
            f"Policy: https://{domain}/guvenlik-politikasi",
        ),
    )

    add(
        "ct_subdomains",
        _recipe(
            "ct_subdomains",
            "Test ortamlarını temizle",
            "Sertifika şeffaflık kayıtları herkese açıktır; test/staging alt alan "
            "adları burada görünür. Kullanılmayan ortamları kapatın, erişimi "
            "kimlik doğrulamayla sınırlayın ve mümkünse wildcard sertifika kullanın.",
            "text",
            f"1. crt.sh üzerinde {domain} için açığa çıkmış alt alan adlarını inceleyin.\n"
            "2. Kullanılmayan test/staging ortamlarını DNS'ten kaldırın.\n"
            "3. Kalan ortamları VPN / IP kısıtı / HTTP Basic Auth ile koruyun.\n"
            "4. Yeni sertifikalarda wildcard kullanımını değerlendirin (sızıntı yüzeyi daralır).",
        ),
    )

    return recipes
