---
katman: state
dosya: modules/hotel/etkinlik-takvimi.md
kim_yazar: UC-H8 (etkinlik-takvimi)
kim_okur: [UC-H1 (sabah-patron-brifingi), UC-H5 (sezon-cash-flow), dashboard]
guncelleme_sikligi: "Haftalık Pazartesi 09:00"
---

# Etkinlik Takvimi — Şema

Bu dosya UC-H8 tarafından haftalık olarak yazılır.
Büyük etkinlikler doluluk projeksiyonu ve fiyat kararını doğrudan etkiler.

## Alanlar

```
son_tarama: <ISO-8601 datetime>
bolge: <string>
pencere_gun: <int>      # kaç günlük pencere tarandı
kaynak: web_search

etkinlikler:
  - ad: <string>
    tarih_baslangic: <YYYY-MM-DD>
    tarih_bitis: <YYYY-MM-DD>
    yer: <string veya null>
    tahmini_katilim: <int veya null>
    tip: <festival | kongre | spor | konser | resmi-tatil | fuar>
    onem: <yüksek | orta | düşük>
    etki: <string — operasyonel etki açıklaması>

buyuk_etkinlik_uyari: <true | false>
uyari_detay: <string veya null>
```

## Önem sınıfı

| Kategori | Katılım | Beklenen Doluluk Etkisi |
|----------|---------|------------------------|
| yüksek | 5.000+ | +15-25% spike |
| orta | 500-5.000 | +5-10% artış |
| düşük | <500 | ihmal edilebilir |

## Örnek değer (demo)

```
son_tarama: 2026-05-19T09:00
bolge: Bodrum
pencere_gun: 14
kaynak: web_search

etkinlikler:
  - ad: Bodrum Yaz Müzik Festivali
    tarih_baslangic: 2026-05-24
    tarih_bitis: 2026-05-26
    yer: Bodrum Kalesi Etekli
    tahmini_katilim: 8000
    tip: festival
    onem: yüksek
    etki: "24-26 Mayıs doluluk spike beklenir, fiyat revizyonu önerilir"

  - ad: Kurban Bayramı
    tarih_baslangic: 2026-06-05
    tarih_bitis: 2026-06-09
    yer: null
    tahmini_katilim: null
    tip: resmi-tatil
    onem: yüksek
    etki: "Yurt içi rezervasyon artışı, domestic fiyat gözden geçir"

buyuk_etkinlik_uyari: true
uyari_detay: "24-26 Mayıs Bodrum Yaz Festivali — 8000+ katılım, fiyat kontrolü önerilir"
```
