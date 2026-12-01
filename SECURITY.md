# Güvenlik Politikası

## Desteklenen sürümler

| Sürüm | Destek |
| --- | --- |
| 1.x | ✅ |

## Zafiyet bildirimi

Lütfen güvenlik açıklarını **herkese açık issue olarak paylaşmayın**.

1. GitHub deposunda **Security → Advisories → Report a vulnerability** yolunu
   kullanarak özel bildirim açın.
2. Bildirimde bulunma adımları, etkilenen dosya/uç ve olası etkiyi yazın.
3. 72 saat içinde ilk yanıtı, doğrulanan bulgular için düzeltme planını
   paylaşmayı hedefliyoruz.

Lütfen yalnızca kendi sahip olduğunuz veya açıkça izin verilmiş sistemlerde test
yapın. Üçüncü taraf alan adlarına yönelik yoğun/otomatik taramalar bu projenin
kapsamı dışıdır.

## Tasarım gereği kapsam

Bu proje **pasif** bir denetim aracıdır:

- Aktif zafiyet taraması, port taraması, kimlik doğrulama denemesi veya exploit
  içermez.
- Yalnızca herkese açık DNS kayıtları, standart TLS el sıkışması, tek bir HTTP
  GET isteği ve Certificate Transparency kayıtları kullanılır.
- Üretilen karne, kapsamlı bir güvenlik denetiminin yerini tutmaz.

## Alınan önlemler

- **SSRF koruması:** Alan adları çözümlenir, özel/loopback/link-local/CGNAT ve
  ayrılmış adresler reddedilir. Yönlendirmeler adım adım yeniden doğrulanır ve
  bağlantı sonrası gerçek eş IP'si (DNS rebinding'e karşı) kontrol edilir.
- **Girdi doğrulama:** Alan adı uzunluğu, etiket kuralları ve IDN dönüşümü
  sıkılaştırılmıştır; IP adresleri ve yerel adlar reddedilir.
- **SQL enjeksiyonu:** Tüm sorgular parametrelidir.
- **XSS:** Arayüz React tarafından kaçışlanır; rozet SVG'si yalnızca sabit
  metin ve sunucu tarafında üretilen not harfini içerir, CSP ile sandbox'lanır.
- **Hız limiti:** IP başına tarama ve rapor limitleri, eşzamanlı tarama tavanı,
  90 saniye zaman aşımı, istatistiklerde TTL önbelleği.
- **Başlıklar:** API ve arayüzde `nosniff`, `X-Frame-Options`, `Referrer-Policy`,
  `Permissions-Policy` ve kısmi CSP.
- **Sır yönetimi:** Depoda anahtar/parola yoktur; `.env*` dosyaları Git dışıdır.

## Bilinen sınırlar

- Hız limiti süreç içi bellektedir. Çok işçili (multi-worker) dağıtımda Redis
  tabanlı paylaşımlı limit önerilir.
- `TRUST_PROXY=1` yalnızca güvenilir bir ters vekil arkasında kullanılmalıdır;
  aksi halde `X-Forwarded-For` sahtelenebilir.
- SQLite tek düğüm için uygundur; yatay ölçeklemede PostgreSQL'e geçin.
- `crt.sh` üçüncü taraf bir hizmettir; kesinti durumunda CT kontrolü ceza
  vermeden atlanır.
- Bağımlılıkları güncel tutun (`npm audit`, `pip-audit`).
