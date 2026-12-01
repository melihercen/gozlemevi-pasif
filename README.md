# Güvenlik Gözlemevi

Türkiye'deki alan adlarının **e-posta kimlik doğrulaması**, **TLS** ve **tarayıcı
güvenlik başlıkları** durumunu %100 pasif yöntemlerle ölçen açık kaynak gözlemevi.

Tek kutucuklu bir sorgu ile 13 kontrol, 100 puan üzerinden A+–F karne, alan adına
özel kopyala-yapıştır düzeltme reçeteleri, paylaşılabilir rapor ve dinamik SVG
rozet üretir. Ana sayfadaki canlı pano, taranan alan adlarının anonim verilerinden
beslenir.

> **Kapsam ve etik:** Hiçbir aktif zafiyet testi, port taraması veya izinsiz
> erişim denemesi yapılmaz. Yalnızca herkese açık DNS kayıtları, standart TLS el
> sıkışması, tek bir HTTP GET isteği ve Certificate Transparency kayıtları
> kullanılır.

---

## Kısa sunum

**Sorun.** Bir alan adı, e-posta göndermek ve web sitesi yayınlamak için yeterli
görünür. Oysa arkasındaki kimlik doğrulama ve tarayıcı korumaları çoğu zaman
eksiktir: SPF/DMARC olmayan bir alan adı kolayca taklit edilir, HSTS/CSP olmayan
bir site tarayıcı seviyesindeki saldırılara açık kalır. Bu eksikler kullanıcıya
görünmez, çünkü site "çalışıyordur".

**Çözüm.** Tek bir alan adı girilir; sistem yalnızca herkese açık kayıtları
sorgulayarak 13 kontrolü puanlar, 100 üzerinden A+–F karne çıkarır ve eksik her
madde için kopyala-yapıştır düzeltme reçetesi üretir. Aynı veriler anonim olarak
Türkiye geneli canlı istatistik panosunu besler.

**Kimin için.** KOBİ'ler ve BT ekipleri, ajanslar ve web stüdyoları, kamu
kurumları, güvenlik araştırmacıları, gazeteciler ve siber güvenlik öğrencileri.

**Neden farklı.**

| Klasik "site tarama" araçları | Güvenlik Gözlemevi |
| --- | --- |
| Aktif tarama, izin ve yük riski | %100 pasif, herkese açık kayıtlar |
| Yalnızca "eksik" der | Kanıt + alan adına özel DNS/Nginx reçetesi |
| Tek seferlik sonuç | 24 saat önbellek, kalıcı rapor, dinamik rozet |
| Bireysel kullanım | Anonim toplu veriyle canlı Türkiye panosu |
| Kapalı kutu | Açık kaynak motor, testler ve dokümantasyon |

> **30 saniyelik anlatım:** "Alan adınız sadece açılmakla güvenli olmaz. E-postanız
> taklit edilebiliyor mu, sertifikanız doğru mu, tarayıcınız onu nasıl koruyor?
> Tek bir alan adı yazın; saniyeler içinde 13 pasif kontrolün karnesini, riskinizi
> ve düzeltme kodunu alın. Hiçbir sisteme yük bindirmeden."

---

## Özellikler

- **Pasif tarama motoru** — SPF, DMARC, CAA, DNSSEC, sertifika zinciri, TLS 1.0–1.3,
  HSTS, CSP, X-Frame-Options, nosniff, Referrer-Policy, sürüm sızıntısı,
  security.txt ve CT alt alan adları.
- **Ağırlıklı puanlama** — 4 kategori, 13 kontrol, 100 puan, A+–F karne.
- **Çözüm reçeteleri** — Eksik her kontrol için alan adına özel DNS kaydı veya
  Nginx/Apache konfigürasyonu; tek tıkla kopyalama.
- **Rapor sayfası** — Kalıcı `/rapor/alanadi.com` bağlantısı, kanıtlı kontrol
  detayları, Open Graph meta etiketleri.
- **Dinamik SVG rozet** — `/api/badge/alanadi.com.svg`; HTML ve Markdown gömme
  kodları.
- **Canlı istatistik paneli** — karne dağılımı, kategori ortalamaları, en sık
  eksik kontroller, son taramalar.
- **Önbellek ve koruma** — 24 saatlik SQLite önbelleği, IP başına kayan pencere
  hız limiti, eşzamanlı tarama sınırı, SSRF koruması (özel IP / localhost reddi),
  yönlendirme hedeflerinin de doğrulanması.
- **Açık/koyu tema**, mobil uyumlu arayüz, erişilebilir kontrast ve azaltılmış
  hareket desteği.

---

## Mimari

```
                    +--------------------------+
  Tarayıcı  ──────► |  Next.js 16 (App Router) |  Vercel
                    |  Tailwind CSS 4, Recharts|
                    +------------+-------------+
                                 | /api/*  (server-side fetch)
                                 ▼
                    +--------------------------+
                    |  FastAPI                 |  Render / VPS
                    |  önbellek · hız limiti   |
                    |  SSRF koruması           |
                    +------------+-------------+
                                 |
                 +---------------+----------------+
                 ▼                                ▼
        +----------------+              +----------------------+
        | SQLite         |              | Pasif tarama motoru  |
        | tarama geçmişi |              | dns · ssl · httpx    |
        +----------------+              +----------------------+
```

| Katman | Teknoloji | Görev |
| --- | --- | --- |
| Tarama motoru | Python, dnspython, ssl, httpx | DNS, TLS ve HTTP başlıklarını pasif sorgular |
| API | FastAPI | Tarama, önbellek, istatistik, rozet, hız limiti |
| Depolama | SQLite (WAL) | 24 saatlik önbellek + anonim istatistik |
| Arayüz | Next.js 16, Tailwind 4, Recharts | Arama, karne, canlı pano, reçeteler |
| Yayın | Vercel + Render/VPS | 7/24 yayın |

Redis/PostgreSQL'e geçiş gerekirse `api/store.py` tek dosyada izole edilmiştir.

---

## Hızlı başlangıç

Gereksinimler: **Python 3.11+**, **Node.js 20.9+**.

### 1) API

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000
```

- API: <http://127.0.0.1:8000>
- Swagger: <http://127.0.0.1:8000/docs>
- Veritabanı: `data/observatory.db` (otomatik oluşur)

### 2) Web

```bash
cd web
cp .env.local.example .env.local   # Windows: copy .env.local.example .env.local
npm install
npm run dev
```

- Arayüz: <http://localhost:3000>

### 3) Tohum veri seti

Grafiklerin boş görünmemesi için 150+ kamuya açık Türk alan adını tarayın:

```bash
# API çalışırken gerekmez; doğrudan motoru kullanır
python scripts/seed.py --workers 4
```

Seçenekler: `--limit 20`, `--refresh` (önbelleği yok say), `--no-ct`.

### 4) Tek alan adı (CLI)

```bash
python -m engine.cli trendyol.com
python -m engine.cli trendyol.com --json
```

---

## Puanlama

| Kategori | Kontrol | Puan |
| --- | --- | ---: |
| **A. E-posta / DNS (35)** | SPF (`-all` = 10, `~all` = 8, `?all` = 5) | 10 |
| | DMARC (`reject` = 15, `quarantine` = 11, `none` = 4) | 15 |
| | CAA kaydı | 5 |
| | DNSSEC imzası + doğrulama | 5 |
| **B. TLS (25)** | Sertifika zinciri + 15+ gün geçerlilik | 10 |
| | Yalnızca TLS 1.2 / 1.3 | 15 |
| **C. HTTP başlıkları (25)** | HSTS (max-age ≥ 180 gün) | 8 |
| | CSP (unsafe-inline/eval cezalı) | 7 |
| | X-Frame-Options / frame-ancestors | 5 |
| | nosniff + Referrer-Policy | 5 |
| **D. Pasif yüzey (15)** | Sürüm bilgisi sızıntısı | 5 |
| | security.txt | 5 |
| | CT alt alan adı analizi | 5 |

**Karne:** 90–100 `A+` · 80–89 `A` · 65–79 `B` · 50–64 `C` · 35–49 `D` · 0–34 `F`

Kısmi uygulamalar tam puan almaz. CT verisi alınamazsa kontrol ceza vermeden
"bilgi" olarak işaretlenir. `www` yayınlayıp kök alan adında A kaydı bulunmayan
sitelerde bağlantı kontrolleri `www` üzerinden yürütülür; DNS kontrolleri her
zaman kök alan adında yapılır.

---

## Kontroller ne anlama geliyor?

Her kontrol **"Nedir? Neden önemli? İyi durum nasıl görünür?"** sorularıyla
açıklanmıştır. Puan ağırlıkları; eksikliğin gerçek dünyadaki yaygınlığı, saldırıya
açıklığı ve düzeltmenin maliyeti gözetilerek belirlenmiştir.

### A. E-posta sahteciliği ve oltalama — 35 puan

Bu kategori, bir saldırganın sizin alan adınızı kullanarak e-posta göndermesini
ve markanızı taklit etmesini zorlaştıran DNS kayıtlarını ölçer. KOBİ'lerde en sık
açık verilen alandır ve doğrudan müşteri kaybına / itibar zararına yol açar.

#### SPF — Sender Policy Framework (10 puan)

**Nedir?** Alan adının DNS TXT kayıtlarında yayınlanan, "bu alan adı adına hangi
sunucular e-posta gönderebilir?" sorusunun cevabıdır. Örnek:
`v=spf1 include:_spf.google.com -all`

**Neden önemli?** Alıcı e-posta sunucusu, gelen iletinin gönderen IP'sini SPF
listesiyle karşılaştırır. Liste tutmuyorsa ileti sahte olabilir. Bu, `From:`
adresinde sizin markanızı taşıyan oltalama e-postalarının önemli bir kısmını
engeller. SPF olmayan alan adları, spam filtrelerinde de itibar kaybeder.

**İyi durum:** Tek bir SPF kaydı ve sıkı bir `-all` (hard fail). Üçüncü taraf
göndericiler (Google Workspace, Mailgun, e-fatura sağlayıcıları) `include:` ile
eklenir. **Zayıf durum:** Kayıt yokluğu, `+all` (herkese izin), birden fazla SPF
kaydı (permerror) veya politika belirtmeyen kayıt.

**Bu projede:** `-all` 10, `~all` 8, `?all` 5, `+all` 1 puan; birden fazla kayıt
ağır cezalandırılır.

#### DMARC — Domain-based Message Authentication (15 puan)

**Nedir?** `_dmarc.alanadi.com` alt alan adında yayınlanan politika kaydıdır.
SPF ve DKIM sonuçlarına göre alıcı sunucunun ne yapacağını ve raporların nereye
gideceğini söyler. Örnek:
`v=DMARC1; p=reject; rua=mailto:dmarc@alanadi.com; pct=100`

**Neden önemli?** SPF tek başına yeterli değildir; saldırgan farklı bir gönderen
adresi kullanarak SPF'yi geçebilir. DMARC, görünen `From:` alanı ile kimlik
doğrulama sonucunu hizalar ve marka taklidine karşı **politika** uygular. Ayrıca
`rua` raporlarıyla kimin sizin adınıza gönderim yaptığını görürsünüz.

| Politika | Anlamı | Güvenlik etkisi |
| --- | --- | --- |
| `p=none` | Sadece izle, raporla | Saldırıyı **engellemez**; ilk kurulum için uygundur |
| `p=quarantine` | Şüpheliyi spam/karantinaya al | Güçlü; geçiş için dengeli |
| `p=reject` | Hiç teslim etme | En güçlü koruma; hedef durum |

**İyi durum:** `p=reject` (veya en az `quarantine`), `pct=100`, çalışan bir `rua`
adresi, `adkim=s; aspf=s` ile sıkı hizalama. **Zayıf durum:** Kayıt yokluğu veya
`p=none` ile bırakılmış "kuruldu ama korumuyor" durumu.

**Bu projede:** `reject` 15, `quarantine` 11, `none` 4 puan; `pct<100` ek ceza
alır.

**DKIM hakkında.** DKIM (DomainKeys Identified Mail), gönderilen e-postaya
kriptografik bir imza ekler ve alıcı sunucu bu imzayı DNS'teki açık anahtarla
doğrular. DMARC, SPF ve DKIM sonuçlarını birleştirerek politikayı uygular. Bu
proje pasif kapsamda DKIM seçicilerini (selector) tahmin etmeye veya tek tek
sorgulamaya çalışmaz; DMARC kaydının varlığını ve politika gücünü ölçer. Yine de
`p=reject` politikasının sağlıklı çalışması için DKIM'in doğru kurulmuş olması
teslimat oranını belirgin şekilde artırır.

#### CAA — Certification Authority Authorization (5 puan)

**Nedir?** Alan adına hangi sertifika otoritelerinin (CA) sertifika basabileceğini
kısıtlayan DNS kaydıdır. Örnek:
`0 issue "letsencrypt.org"`

**Neden önemli?** CAA yoksa herhangi bir CA, alan adınız için sertifika
basabilir. Yanlış yapılandırılmış bir CA süreci veya kötü niyetli bir talep,
markanız adına geçerli sertifika üretilmesine yol açabilir. CAA ayrıca
`iodef` ile yetkisiz sertifika taleplerini bildireceğiniz adresi tanımlar.

**İyi durum:** Kullandığınız CA'lar için `issue` / `issuewild` ve bir `iodef`
iletişim adresi. **Zayıf durum:** Hiç CAA kaydı olmaması.

**Bu projede:** Geçerli CAA kaydı 5 puan; kayıt yoksa 0.

#### DNSSEC — DNS Security Extensions (5 puan)

**Nedir?** DNS yanıtlarının dijital olarak imzalanması ve bu imzanın alan adı
zinciri boyunca (kök → TLD → alan adı) doğrulanmasıdır.

**Neden önemli?** DNS zehirlenmesi veya araya giren bir saldırgan, SPF/DMARC/CAA
kayıtlarınızı değiştirirse diğer tüm e-posta korumalarınız anlamsız kalır. DNSSEC,
yanıtın gerçekten sizin bölgenizden geldiğini kanıtlar. Türkiye'de yaygınlığı
düşüktür; bu yüzden 5 puanlık tamamlayıcı bir kontrol olarak ele alınır.

**İyi durum:** Alan adı imzalı (DNSKEY), üst bölgede DS kaydı var ve doğrulayan
çözümleyici `AD` bayrağını döndürüyor. **Zayıf durum:** İmza yok veya zincir
doğrulanmıyor.

**Bu projede:** Yerel çözümleyici doğrulamıyorsa genel doğrulayıcıyla (1.1.1.1 /
8.8.8.8) teyit edilir.

### B. HTTPS ve TLS şifreleme kalitesi — 25 puan

#### Sertifika geçerliliği (10 puan)

**Nedir?** Sunucunun sunduğu X.509 sertifikasının güvenilir bir CA tarafından
imzalanması, alan adıyla eşleşmesi ve süresinin dolmamış olmasıdır.

**Neden önemli?** Süresi dolmuş veya güvenilmeyen sertifika tarayıcıda kırmızı
uyarı üretir; kullanıcı kaybı, itibar kaybı ve araya giren saldırı riski doğurur.
Sertifika yenileme süreçlerindeki aksaklıklar bu nedenle sık görülür; 15 günlük
tampon, son dakika kesintilerini yakalamak içindir.

**İyi durum:** Zincir doğrulanıyor, ana makine adı eşleşiyor ve bitişe 15 günden
fazla var. **Zayıf durum:** Doğrulama hatası, süre dolması veya 15 günden az
ömür.

**Bu projede:** Doğrulanmış zincir + 15+ gün 10 puan; yaklaşan bitiş 6 puan;
doğrulama hatası / süre dolması 0.

#### TLS protokol sürümleri (15 puan)

**Nedir?** Sunucunun kabul ettiği TLS sürümleridir: TLS 1.0, 1.1, 1.2 ve 1.3.

**Neden önemli?** TLS 1.0/1.1, modern kriptografik standartlarca kullanımdan
kaldırılmıştır; zayıf şifre setleri ve downgrade saldırılarına zemin hazırlar.
PCI DSS gibi uyumluluk çerçeveleri de 1.2'yi minimum kabul eder. TLS 1.3 ise daha
hızlı el sıkışma ve daha güçlü gizlilik sağlar.

**İyi durum:** Yalnızca TLS 1.2 ve TLS 1.3 açık; TLS 1.0/1.1 kapalı. **Zayıf
durum:** Legacy sürümlerin açık kalması veya yalnızca eski sürümlerin desteklenmesi.

**Bu projede:** Dört sürüm ayrı ayrı el sıkışmayla denenir (OpenSSL güvenlik
seviyesi düşürülerek legacy tespit edilir). Yalnızca 1.2+1.3 → 15 puan; legacy
açıksa ciddi kesinti uygulanır.

### C. HTTP güvenlik başlıkları — 25 puan

Tek bir `GET` isteğinin yanıt başlıkları incelenir. Bu başlıklar, sunucu tarafı
kod doğru olsa bile tarayıcının saldırıya karşı nasıl davranacağını belirler.

#### HSTS — Strict-Transport-Security (8 puan)

**Nedir?** Tarayıcıya "bu siteye bir daha asla HTTP üzerinden bağlanma" diyen
başlıktır: `Strict-Transport-Security: max-age=31536000; includeSubDomains`

**Neden önemli?** İlk HTTP isteğini ele geçiren saldırgan, kullanıcıyı sahte bir
HTTP sayfasına yönlendirebilir (SSL stripping) veya oturum çerezini çalabilir.
HSTS bu pencereyi kapatır. `includeSubDomains` alt alan adlarını da kapsar;
`preload` tarayıcıya önceden yüklenmiş listeye girmeyi sağlar.

**İyi durum:** `max-age` en az 180 gün (tercihen 1 yıl), `includeSubDomains`.
**Zayıf durum:** Başlık yokluğu veya çok kısa `max-age`.

**Bu projede:** ≥180 gün 8 puan; daha kısa süreler kademeli puan alır.

#### CSP — Content-Security-Policy (7 puan)

**Nedir?** Sayfanın hangi kaynaklardan script, stil, görsel, çerçeve ve bağlantı
yükleyebileceğini tanımlayan politikadır. Örnek:
`default-src 'self'; script-src 'self'; object-src 'none'`

**Neden önemli?** Bir XSS açığı olsa bile CSP, saldırganın harici kod çalıştırmasını
ve veri sızdırmasını engelleyebilir. `unsafe-inline` ve `unsafe-eval` CSP'yi büyük
ölçüde etkisizleştirir; nonce veya hash tabanlı yaklaşım tercih edilir.

**İyi durum:** Kaynakları kısıtlayan, `unsafe-inline`/`unsafe-eval` içermeyen
politika; `frame-ancestors`, `base-uri`, `form-action` gibi tamamlayıcı direktifler.
**Zayıf durum:** Başlık yokluğu veya yalnızca gevşek bir politika.

**Bu projede:** Güçlü CSP 7, `unsafe-*` içeren CSP 4 puan.

#### Clickjacking koruması (5 puan)

**Nedir?** Sayfanın başka bir site içinde iframe ile gömülmesini engelleyen
`X-Frame-Options` veya CSP `frame-ancestors` direktifidir.

**Neden önemli?** Saldırgan, sitenizi görünmez bir iframe içine yerleştirip
kullanıcıya farklı bir düğme tıklatarak işlem yaptırabilir (clickjacking):
para transferi, beğeni, izin verme vb.

**İyi durum:** `DENY` / `frame-ancestors 'none'` veya en az `SAMEORIGIN` /
`frame-ancestors 'self'`. **Zayıf durum:** Hiçbirinin olmaması.

#### MIME sniffing ve Referrer politikası (5 puan)

**Nedir?** `X-Content-Type-Options: nosniff`, tarayıcının içerik türünü tahmin
etmesini engeller. `Referrer-Policy` ise dış bağlantılara hangi URL bilgisinin
gideceğini belirler.

**Neden önemli?** Yanlış MIME yorumu, yüklenen bir dosyanın script olarak
çalıştırılmasına yol açabilir. Gevşek referrer politikası ise URL'lerdeki token,
arama terimi veya kişisel bilgilerin üçüncü taraflara sızmasına neden olur.

**İyi durum:** `nosniff` + `strict-origin-when-cross-origin` (veya daha sıkı).
**Zayıf durum:** Başlıkların yokluğu.

### D. Pasif yüzey ve bilgi ifşası — 15 puan

#### Sunucu sürümü sızıntısı (5 puan)

**Nedir?** `Server: Apache/2.4.49` veya `X-Powered-By: PHP/7.4` gibi yanıt
başlıklarıdır.

**Neden önemli?** Saldırgan, çalışan yazılımın tam sürümünü öğrenerek o sürüme
ait bilinen CVE'leri doğrudan hedefleyebilir. Sürüm bilgisini gizlemek tek başına
koruma sağlamaz ama saldırının maliyetini artırır.

**İyi durum:** Başlıklar gizli veya sürümsüz. **Zayıf durum:** Tam sürüm numarası.

**Bu projede:** `Server`/`X-Powered-By` sürüm içeriyorsa 0; sürümsüz kimlik 3;
hiçbiri yoksa 5 puan.

#### security.txt (5 puan)

**Nedir?** `/.well-known/security.txt` adresinde yayınlanan, güvenlik
araştırmacılarının size nasıl ulaşacağını tanımlayan standart dosyadır (RFC 9116).

**Neden önemli?** Bir araştırmacı sitede açık bulduğunda doğru kanalı bilmezse
ya kamuya açık paylaşır ya da hiç bildirmez. `security.txt`, sorumlu açıklama
sürecini kolaylaştırır ve kurumsal itibarı korur.

**İyi durum:** `Contact`, `Expires`, `Canonical` alanlarıyla yayında. **Zayıf
durum:** Dosyanın olmaması.

#### Certificate Transparency alt alan adı özeti (5 puan)

**Nedir?** `crt.sh` gibi CT günlüklerindeki, alan adınız için düzenlenmiş tüm
sertifikaların ve alt alan adlarının pasif özetidir.

**Neden önemli?** Sertifika şeffaflığı herkese açıktır. Unutulmuş `test.`,
`staging.`, `dev.` alt alan adları saldırganların kolayca bulacağı ek saldırı
yüzeyleridir; çoğu zaman zayıf kimlik doğrulama veya eski yazılımla çalışırlar.

**İyi durum:** Test/geliştirme kalıbı taşıyan alt alan adlarının bulunmaması veya
erişimin kısıtlanmış olması. **Zayıf durum:** Çok sayıda açık test/staging
sertifikası.

**Bu projede:** Riskli kalıp yoksa 5, 1–2 ise 3, daha fazlaysa 1 puan. CT kaynağı
erişilemezse kontrol ceza vermeden "bilgi" olarak geçer.

### Bir saldırı senaryosu

Bir alan adında SPF ve DMARC yoksa saldırgan `destek@markaniz.com` adresinden
müşterilerinize oltalama e-postası gönderebilir. CAA yoksa başka bir CA'dan
markanız adına sertifika alınabilir. HSTS yoksa kullanıcı HTTP'ye yönlendirilip
oturumu çalınabilir. CSP yoksa bir XSS açığı doğrudan kötüye kullanılabilir.
DNSSEC yoksa DNS kayıtlarınızın yolda değiştirilmesi tüm bu korumaları boşa
çıkarabilir. Karne, bu zincirdeki zayıf halkayı görünür kılar.

---

## API uçları

| Uç | Açıklama |
| --- | --- |
| `GET /api/scan?domain=ornek.com&refresh=false` | Tarama (24 saat önbellek) |
| `GET /api/report/{domain}` | Rapor sayfası için taze/önbellekli sonuç |
| `GET /api/stats` | Anonim toplu istatistikler |
| `GET /api/badge/{domain}.svg` | Son sonuçtan SVG rozet (tarama tetiklemez) |
| `GET /api/health` | Sağlık kontrolü |
| `GET /docs` | OpenAPI / Swagger |

Örnek:

```bash
curl "http://127.0.0.1:8000/api/scan?domain=ornek.com"
curl "http://127.0.0.1:8000/api/stats"
```

Hız limitleri: tarama `40 / 15 dk / IP`, rapor `120 / saat / IP`
(ortam değişkenleriyle ayarlanır). Önbellek isabetleri limite dahil değildir.

---

## Ortam değişkenleri

Kök `.env.example` API için, `web/.env.local.example` arayüz içindir.

| Değişken | Varsayılan | Açıklama |
| --- | --- | --- |
| `DB_PATH` | `data/observatory.db` | SQLite yolu |
| `CACHE_HOURS` | `24` | Önbellek süresi |
| `SCAN_CONCURRENCY` | `3` | Eşzamanlı tarama |
| `RATE_LIMIT_SCANS` / `RATE_WINDOW_SECONDS` | `40` / `900` | Tarama limiti |
| `RATE_LIMIT_REPORTS` / `RATE_WINDOW_REPORTS` | `120` / `3600` | Rapor limiti |
| `CORS_ORIGINS` | localhost:3000 | İzinli frontend origin'leri |
| `TRUST_PROXY` | `0` | `X-Forwarded-For`'a güven |
| `SCANNER_USER_AGENT` | nötr varsayılan | Tarama isteklerinde görünen UA; repo/site adresinizi ekleyin |
| `NEXT_PUBLIC_API_BASE` | `http://127.0.0.1:8000` | Tarayıcıdan API adresi |
| `API_BASE` | `NEXT_PUBLIC_API_BASE` | Sunucu tarafı API adresi |
| `NEXT_PUBLIC_SITE_URL` | `http://localhost:3000` | Kanonik site adresi |

---

## Yayın

### API — Render / VPS

1. Depoyu bağlayın, build: `pip install -r requirements.txt`.
2. Start: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`.
3. Kalıcı disk oluşturun ve `DB_PATH=/var/data/observatory.db` verin
   (Render'da diski olmayan servislerde SQLite her deploy'da sıfırlanır).
4. `CORS_ORIGINS=https://alanadiniz.com`, `TRUST_PROXY=1` ayarlayın.
5. Tohum taramayı bir kez çalıştırın: `python scripts/seed.py --workers 3`.

### Web — Vercel

1. Root directory: `web`.
2. `NEXT_PUBLIC_API_BASE=https://api.alanadiniz.com`
3. `API_BASE=https://api.alanadiniz.com`
4. `NEXT_PUBLIC_SITE_URL=https://alanadiniz.com`

Rozetler `<img>` ile doğrudan API alan adından yüklenir; API'nin herkese açık ve
HTTPS olması gerekir.

---

## Proje yapısı

```
engine/
  scanner.py     pasif tarama motoru ve puanlama
  recipes.py     kopyala-yapıştır düzeltme reçeteleri
  cli.py         terminal arayüzü
api/
  main.py        FastAPI uçları ve SVG rozet
  store.py       SQLite önbellek + istatistik
  security.py    hız limiti, istemci IP
web/
  app/           Next.js sayfaları (/ ve /rapor/[domain])
  components/    karne, pano, arama, kopyalama, rozet bileşenleri
  lib/           API istemcisi ve tipler
scripts/
  seed.py        tohum veri seti tarayıcısı
  domains.txt    150+ Türk alan adı
tests/
  test_engine.py çevrimdışı birim testleri
```

---

## Testler

```bash
python -m unittest discover -s tests -v
```

Ağ erişimi gerektirmez; alan adı doğrulama, puanlama eşikleri ve reçete üretimi
test edilir.

---

## Güvenlik

Sorun bildirimi ve kapsam için [`SECURITY.md`](SECURITY.md) dosyasına bakın.

- Depoda API anahtarı, token, parola veya kişisel veri **yoktur**; tüm gizli
  değerler ortam değişkenlerinden okunur.
- `.env`, `.env.local`, SQLite veritabanı, loglar, ekran görüntüleri, `.venv`,
  `node_modules` ve `.next` `.gitignore` ile dışlanmıştır.
- SSRF: özel/loopback/link-local/CGNAT adresler reddedilir, her yönlendirme
  hedefi yeniden doğrulanır ve bağlantı sonrası gerçek eş IP'si kontrol edilir
  (DNS rebinding savunması).
- SQL sorguları parametrelidir; arayüz React kaçışlaması ve kısmi CSP kullanır;
  rozet SVG'si sandbox CSP ile sunulur.
- IP başına hız limiti, eşzamanlı tarama tavanı, 90 sn zaman aşımı ve istatistik
  TTL önbelleği ile kaynak tüketimi sınırlandırılır.
- CI her push'ta birim testlerini ve üretim derlemesini çalıştırır. Dependabot
  pip/npm/GitHub Actions bağımlılıklarını haftalık takip eder.

Yayın öncesi kontrol:

```bash
git status --short          # yalnızca kaynak dosyalar görünmeli
cd web && npm audit --omit=dev && cd ..
pip install -r requirements-dev.txt   # pip-audit dahil
pip-audit -r requirements.txt
```

## Yasal not

Bu araç yalnızca pasif ve herkese açık verileri kullanır. Yine de tarama yaparken
hedef sitelerin kullanım koşullarına ve yerel mevzuata uymak kullanıcının
sorumluluğundadır. Karne, kapsamlı bir güvenlik denetiminin veya sızma testinin
yerini tutmaz.

## Lisans

MIT
