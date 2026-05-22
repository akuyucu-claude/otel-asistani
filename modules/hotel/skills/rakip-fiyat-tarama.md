---
name: rakip-fiyat-tarama
module: hotel
version: 0.1.0
status: skeleton
description: "Rakip otellerin Booking.com & Google Hotels'teki güncel fiyatlarını tara, parite sapması risklerini brifinge ekle"
platforms: [linux]
metadata:
  layer: L3-vertical
  prd: docs/PRD-otel-asistani.md
  uc: UC-H6
  phase: V1
  rationale: "Public fiyat verisi — API aboneliği olmadan web_extract ile OTA görünürlüğü"
requires:
  tools: [web_search, web_extract]
  connectors: []
  vault:
    - modules/hotel/otel.md                     # otel adı, lokasyon, rakip listesi
    - modules/hotel/rate-monitor.md             # mevcut ihlal durumu (okur)
    - modules/hotel/rakip-fiyatlar.md           # yazar (STATE)
    - modules/hotel/learning/rate-patterns.md   # okunan öğrenme kaydı
  languages: [tr]
triggers:
  - cron: "0 8,14 * * *"          # 08:00 + 14:00 günde 2×
  - on-demand:rakip-fiyat
  - on-demand:piyasa-fiyat
outputs:
  - vault: modules/hotel/rakip-fiyatlar.md
  - dashboard-widget: competitor-rates
  - notify: gateway:owner (eğer kendi fiyatımız rakibin %15+ üstündeyse)
inference:
  default_model: claude-haiku-4-5
  pii_redaction: none
---

# Rakip Fiyat Tarama (UC-H6, V1)

> **Status:** Skeleton.
> **Amaç:** OTA API aboneliği olmadan public web verisiyle rakip fiyat izleme.

## Tetikleyiciler

- Sabah 08:00 + öğleden sonra 14:00 (pick-up öncesi anlamlı)
- Patron "rakip fiyat" veya "piyasa fiyat"

## Workflow (özet)

1. `vault/modules/hotel/otel.md` dosyasından oku:
   - Otelin adı, bulunduğu şehir/bölge, yıldız sayısı
   - `rakipler:` listesi (otel adları)
2. `web_search` ile her rakip için: `"{otel_adı} site:booking.com fiyat {tarih}"`
3. `web_extract` ile Booking.com ve Google Hotels'ten ilk sonuç sayfasını parse et
4. Kendi fiyatımızla kıyasla (varsa `rate-monitor.md`'den okur)
5. Sapma varsa (kendi fiyat > rakip medyanın %15+): uyarı flag koy
6. `rakip-fiyatlar.md`'ye yaz

## Vault yazımı

```
vault/modules/hotel/rakip-fiyatlar.md
```

**KRİTİK:** Dosyanın ilk satırları kesinlikle aşağıdaki `key: value` formatında olmalı (dashboard otomatik parse eder):

```
son_tarama: 2026-05-20T14:00
rakip_medyan: 2350
sapma_yuzdesi: +14.9
durum: dikkat
```

`durum` değerleri: `ok` (sapma <%10), `dikkat` (%10-20), `kritik` (>%20).
Bu 4 satırdan sonra istediğin zengin markdown formatında devam edebilirsin.

### Çıktı şeması

```
son_tarama: 2026-05-20T14:00
tarih_hedef: 2026-05-21
bizim_fiyat_booking: 2700
rakip_medyan: 2350
rakip_min: 2100
rakip_max: 2900
sapma_yuzdesi: +14.9
durum: dikkat

rakipler:
  - ad: "Otel Adası"
    fiyat: 2350
    kaynak: booking.com
  - ad: "Marina Resort"
    fiyat: 2100
    kaynak: booking.com
  - ad: "Palmiye Hotel"
    fiyat: 2900
    kaynak: google-hotels
```

## Brifing entegrasyonu

UC-H1 (`sabah-patron-brifingi`) `rakip-fiyatlar.md`'yi okur. Sapma varsa:
```
🔎 Piyasa rakip medyanı ₺2.350 — bizim Booking fiyatımız ₺2.700 (+%15) ⚠
```

## Pitfalls

- Booking.com render JavaScript kullanır; `web_extract` ham HTML alır — bazı fiyatlar eksik gelebilir
- Fiyatlar konuk türüne/tarihe göre değişir; "standart oda, en yakın 2 gecelik" varsayımıyla standart tut
- Rakip listesi boşsa `otel.md`'de tanımlı değil demektir — onboarding uyarısı ver
- Google Hotels sonuçları lokasyon spesifik olabilir — VPN/proxy gerektirmez, public data

## Referans

- `modules/hotel/vault-schema/rate-monitor.md`
- `modules/hotel/skills/rate-parity-monitor.md`
