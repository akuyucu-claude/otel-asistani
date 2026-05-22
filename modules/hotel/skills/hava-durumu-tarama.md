---
name: hava-durumu-tarama
module: hotel
version: 0.1.0
status: skeleton
description: "Otel lokasyonu için 7 günlük hava tahminini çek, yoğun yağış/sıcak hava alertlerini hazırla"
platforms: [linux]
metadata:
  layer: L3-vertical
  prd: docs/PRD-otel-asistani.md
  uc: UC-H7
  phase: V1
  rationale: "Hava durumu = konuk deneyimini etkileyen kontrol dışı değişken; proaktif mesaj hazırlığı"
requires:
  tools: [web_extract]
  connectors: []
  vault:
    - modules/hotel/otel.md               # lokasyon bilgisi (şehir, koordinat)
    - modules/hotel/hava-durumu.md        # yazar (STATE)
    - modules/hotel/otel-faq.md           # okur (kapalı aktivite önerileri için)
  languages: [tr]
triggers:
  - cron: "0 6 * * *"          # Her gün 06:00 (brifingden önce hazır olsun)
  - on-demand:hava-durumu
outputs:
  - vault: modules/hotel/hava-durumu.md
  - dashboard-widget: weather-forecast
  - notify: gateway:owner (yoğun yağış veya 40°C+ uyarısı)
inference:
  default_model: claude-haiku-4-5
  pii_redaction: none
---

# Hava Durumu Tarama (UC-H7, V1)

> **Status:** Skeleton.
> **Amaç:** Open-Meteo gibi ücretsiz public API'lardan (JSON endpoint) veya wttr.in'den hava tahminini çekip vault'a yaz.

## Tetikleyiciler

- Her gün 06:00 (UC-H1 brifinginden önce hazır)
- Patron "hava durumu"

## Workflow (özet)

1. `otel.md` → şehir/koordinat oku
2. `web_extract` ile `https://wttr.in/{şehir}?format=j1` JSON uç noktasını çek (public, no auth)
   - Alternatif: `https://api.open-meteo.com/v1/forecast?latitude=...&longitude=...&daily=temperature_2m_max,precipitation_sum`
3. 7 günlük özeti parse et: max_temp, min_temp, yağış_mm, hava_kodu
4. Kritik eşikleri kontrol et:
   - Yağış ≥ 20mm/gün → "şemsiye + kapalı plan" uyarısı
   - Sıcaklık ≥ 38°C → "öğle mola saatleri, havuz kapasitesi" uyarısı
   - Fırtına kodu (kod 95+) → "aktivite iptali riski" uyarısı
5. `hava-durumu.md`'ye yaz

## Vault yazımı

```
vault/modules/hotel/hava-durumu.md
```

**KRİTİK:** Dosyanın ilk satırları kesinlikle aşağıdaki `key: value` formatında olmalı (başka hiçbir şey olmamalı — dashboard bu satırları otomatik parse eder):

```
son_tarama: 2026-05-20T06:02
lokasyon: Bodrum
kaynak: wttr.in
uyari_aktif: false
uyari_detay: —
```

Eğer uyarı varsa `uyari_aktif: true` ve `uyari_detay:` alanını doldur.
Bu 5 satırdan sonra istediğin zengin markdown formatında devam edebilirsin.

### Çıktı şeması

```
son_tarama: 2026-05-20T06:02
lokasyon: Bodrum
kaynak: wttr.in

tahmin:
  - tarih: 2026-05-20
    max_c: 29
    min_c: 18
    yagis_mm: 0
    durum: Güneşli
  - tarih: 2026-05-21
    max_c: 31
    min_c: 19
    yagis_mm: 0
    durum: Parçalı bulutlu
  - tarih: 2026-05-22
    max_c: 24
    min_c: 17
    yagis_mm: 18
    durum: Yağmurlu
    uyari: şemsiye-kapalı-plan

uyari_aktif: true
uyari_detay: "22 Mayıs 18mm yağış tahmin — açık aktiviteler için B planı hazırla"
```

## Brifing entegrasyonu

UC-H1 bu dosyayı okur, hava kötüyse brifinge ekler:
```
🌧 22 Mayıs: 18mm yağış tahmin. Plaj aktiviteleri için B planı hazırlayın.
```

## Pitfalls

- wttr.in public hizmet — zaman zaman timeout; fallback olarak open-meteo dene
- Koordinat yoksa şehir adıyla çalış (wttr.in şehir adı kabul eder)
- Hava tahminleri 5+ gün için güvenilirlik düşer — 7. günü "tahmini" olarak işaretle
- Lokasyon otel özelinde değil (havalimanı veya şehir merkezi sensörü olabilir)

## Referans

- Public API: `https://wttr.in/{city}?format=j1` (no key required)
- Alternatif: `https://api.open-meteo.com/v1/forecast` (no key required)
- `modules/hotel/otel-faq.md` (kapalı aktivite alternatifleri)
