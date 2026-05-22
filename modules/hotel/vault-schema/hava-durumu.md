---
katman: state
dosya: modules/hotel/hava-durumu.md
kim_yazar: UC-H7 (hava-durumu-tarama)
kim_okur: [UC-H1 (sabah-patron-brifingi), UC-H5 (sezon-cash-flow), dashboard]
guncelleme_sikligi: "Günlük 06:00"
---

# Hava Durumu — Şema

Bu dosya UC-H7 tarafından her sabah 06:00'da yazılır.
UC-H1 brifing'e ekler; dashboard "Dış Kaynaklar" widget'ında gösterir.

## Alanlar

```
son_tarama: <ISO-8601 datetime>
lokasyon: <şehir adı>
kaynak: <wttr.in | open-meteo>

tahmin:
  - tarih: <YYYY-MM-DD>
    max_c: <int>
    min_c: <int>
    yagis_mm: <float>
    durum: <Güneşli | Parçalı bulutlu | Yağmurlu | Fırtınalı>
    uyari: <null | şemsiye-kapalı-plan | aktivite-iptali-riski | havuz-kapasitesi>

uyari_aktif: <true | false>
uyari_detay: <string veya null>
```

## Örnek değer (demo)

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
    uyari: null
  - tarih: 2026-05-21
    max_c: 31
    min_c: 19
    yagis_mm: 0
    durum: Parçalı bulutlu
    uyari: null
  - tarih: 2026-05-22
    max_c: 24
    min_c: 17
    yagis_mm: 18
    durum: Yağmurlu
    uyari: şemsiye-kapalı-plan
  - tarih: 2026-05-23
    max_c: 27
    min_c: 18
    yagis_mm: 3
    durum: Parçalı bulutlu
    uyari: null

uyari_aktif: true
uyari_detay: "22 Mayıs 18mm yağış tahmin — açık aktiviteler için B planı hazırlayın"
```
