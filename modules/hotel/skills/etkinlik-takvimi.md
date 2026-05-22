---
name: etkinlik-takvimi
module: hotel
version: 0.1.0
status: skeleton
description: "Bölgede önümüzdeki 2 haftada rezervasyon doluluk oranını etkileyecek etkinlikleri, festivalleri ve tatilleri tara"
platforms: [linux]
metadata:
  layer: L3-vertical
  prd: docs/PRD-otel-asistani.md
  uc: UC-H8
  phase: V1
  rationale: "Yerel etkinlikler doluluk spike'larının en önemli dış öngörüsü — proaktif fiyat/kapasite kararı"
requires:
  tools: [web_search, web_extract]
  connectors: []
  vault:
    - modules/hotel/otel.md               # lokasyon, hedef pazarlar
    - modules/hotel/sezon-pattern.md      # beklenen yoğun dönemler (kontrol için)
    - modules/hotel/etkinlik-takvimi.md   # yazar (STATE)
    - modules/hotel/sezon-projeksiyon.md  # okur — projeksiyon girdisi olarak besler
  languages: [tr, en]
triggers:
  - cron: "0 9 * * 1"          # Her Pazartesi 09:00 (haftalık)
  - on-demand:etkinlik
  - on-demand:bölge-etkinlik
outputs:
  - vault: modules/hotel/etkinlik-takvimi.md
  - dashboard-widget: local-events
  - notify: gateway:owner (büyük etkinlik tespitinde — 5000+ kişi beklenen)
inference:
  default_model: claude-haiku-4-5
  pii_redaction: none
---

# Etkinlik Takvimi (UC-H8, V1)

> **Status:** Skeleton.
> **Amaç:** Bölge etkinliklerini proaktif tespit ederek doluluk/fiyat optimizasyonuna girdi sağla.

## Tetikleyiciler

- Her Pazartesi 09:00 (haftalık güncelleme)
- Patron "etkinlik" veya "bölge etkinlik"

## Workflow (özet)

1. `otel.md` → şehir ve bölge oku
2. `web_search` sorguları:
   - `"[şehir] etkinlik [ay] [yıl]"`
   - `"[şehir] festival [ay] [yıl]"`
   - `"[şehir] kongre fuar [tarih_aralığı]"`
   - `"[şehir] public holiday [tarih_aralığı]"`
3. `web_extract` ile sonuç sayfalarını parse et
4. Etkinlik listesini çıkar: ad, tarih, tahmini_katilim, tipi
5. Önem skorla:
   - Büyük (5000+): yüksek
   - Orta (500-5000): orta
   - Küçük (<500): düşük
6. `etkinlik-takvimi.md`'ye yaz
7. `sezon-projeksiyon.md` UC-H5 tarafından kullanılır — bu dosyaya referans verir

## Vault yazımı

```
vault/modules/hotel/etkinlik-takvimi.md
```

**KRİTİK:** Dosyanın ilk satırları kesinlikle aşağıdaki `key: value` formatında olmalı (dashboard otomatik parse eder):

```
son_tarama: 2026-05-20T09:00
buyuk_etkinlik_uyari: false
uyari_detay: —
```

Büyük etkinlik (5000+ kişi) varsa `buyuk_etkinlik_uyari: true` ve `uyari_detay:` doldur.
Bu 3 satırdan sonra istediğin zengin markdown formatında devam edebilirsin.

### Çıktı şeması

```
son_tarama: 2026-05-20T09:00
bolge: Bodrum
pencere_gun: 14
kaynak: web_search

etkinlikler:
  - ad: "Bodrum Yaz Müzik Festivali"
    tarih_baslangic: 2026-05-24
    tarih_bitis: 2026-05-26
    yer: Bodrum Kalesi Etekli
    tahmini_katilim: 8000
    tip: festival
    onem: yüksek
    etki: "24-26 Mayıs doluluk spike beklenir, fiyat gözden geçir"

  - ad: "Ege Turizm Kongresi"
    tarih_baslangic: 2026-05-28
    tarih_bitis: 2026-05-29
    yer: Bodrum Marina
    tahmini_katilim: 1200
    tip: kongre
    onem: orta
    etki: "B2B misafir segmenti"

  - ad: "Kurban Bayramı"
    tarih_baslangic: 2026-06-05
    tarih_bitis: 2026-06-09
    tip: resmi-tatil
    onem: yüksek
    etki: "Yurt içi rezervasyon artışı — domestic segment fiyat revizyonu"

buyuk_etkinlik_uyari: true
uyari_detay: "24-26 Mayıs Bodrum Yaz Festivali — 8000+ katılım, doluluk kontrolü acil"
```

## Projeksiyon entegrasyonu

UC-H5 (`sezon-cash-flow`) bu dosyayı okur:
```
Önümüzdeki 14 günde 2 büyük etkinlik → doluluk tahmin düzeltmesi: +8%
```

## Pitfalls

- Web arama sonuçları bazen geçmiş etkinlikleri döndürür — tarih filtresi uygula
- Katılım tahminleri kaynağa göre büyük sapabilir — en düşük rakamı kullan
- Çok yerel etkinlikler (köy festivali vb.) web'de çıkmayabilir — false negative normal
- Konuşma dilinde sorgula: "Bodrum etkinlik Mayıs 2026" formatı Türkçe sonuç verir

## Referans

- `modules/hotel/skills/sezon-cash-flow.md`
- `modules/hotel/vault-schema/VAULT.md` — STATE katmanı
