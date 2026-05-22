---
katman: state
dosya: modules/hotel/rakip-fiyatlar.md
kim_yazar: UC-H6 (rakip-fiyat-tarama)
kim_okur: [UC-H1 (sabah-patron-brifingi), UC-H3 (rate-parity-monitor), dashboard]
guncelleme_sikligi: "Günde 2× (08:00 ve 14:00)"
---

# Rakip Fiyatlar — Şema

Bu dosya UC-H6 tarafından yazılır. UC-H1 brifinge giriş için, dashboard ise
"Dış Kaynaklar" widget'ı için okur.

## Alanlar

```
son_tarama: <ISO-8601 datetime>
tarih_hedef: <YYYY-MM-DD>          # hangi gece için fiyat karşılaştırması
bizim_fiyat_booking: <int TRY>     # kendi OTA fiyatımız (otomasyon ile çekilirse)
rakip_medyan: <int TRY>
rakip_min: <int TRY>
rakip_max: <int TRY>
sapma_yuzdesi: <"+14.9" | "-5.2">  # pozitif = biz pahalıyız
durum: <ok | dikkat | kritik>       # ok: ±%10, dikkat: %10-20, kritik: >%20

rakipler:
  - ad: <string>
    fiyat: <int TRY>
    kaynak: <booking.com | google-hotels | expedia>
    oda_tipi: <string veya null>
```

## Örnek değer (demo)

```
son_tarama: 2026-05-20T14:03
tarih_hedef: 2026-05-21
bizim_fiyat_booking: 2700
rakip_medyan: 2350
rakip_min: 2100
rakip_max: 2900
sapma_yuzdesi: +14.9
durum: dikkat

rakipler:
  - ad: Otel Adası
    fiyat: 2350
    kaynak: booking.com
  - ad: Marina Resort
    fiyat: 2100
    kaynak: booking.com
  - ad: Palmiye Hotel
    fiyat: 2900
    kaynak: google-hotels
```
