# Rate Parity Öğrenilen Kalıplar

# KATMAN: learning
# KİM YAZAR: rate-parity-monitor (UC-H3) — ihlal çözüldükten sonra
# KİM OKUR: rate-parity-monitor — yeni ihlal tespitinde öneri üretmek için
# AMAÇ: Hangi OTA'nın ne zaman neden fiyat saptığını, nasıl çözüldüğünü öğrenmek
#
# Öğrenme döngüsü:
#   1. Rate parity ihlali tespit edilir
#   2. Sahip düzeltme yapar (platform arayüzünden veya kanal yöneticisinden)
#   3. Agent çözüm sonrasını izler, pattern'ı kaydeder
#   4. Sonraki ihlalde: "Geçen sefer Booking.com hafta sonu -%8 sapma yaptı,
#      çözüm: kanalda minimum fiyat kuralı güncellendi" bağlamıyla öneri üretir

---

## Tespit Edilen Kalıplar

# Format:
# ### PATTERN-001
# tarih: YYYY-MM-DD
# ota: Booking.com | Expedia | Airbnb | Otelz
# sapma_tipi: pozitif (bizden pahalı) | negatif (bizden ucuz)
# sapma_yuzdesi: 0
# tetikleyici: REPLACE_ME  # örn: "OTA promosyon günleri", "kanal yöneticisi senkron hatası"
# cozum: REPLACE_ME
# sure_saat: 0  # ihlalden çözüme kaç saat

REPLACE_ME

---

## OTA Güvenilirlik Skoru

# Agent tarafından güncellenir. Sahip okur.
# Format: ota | ihlal_sayisi_90gun | ort_cozum_suresi_saat | guvenilirlik

# Booking.com | 0 | 0 | -
# Expedia | 0 | 0 | -
# Airbnb | 0 | 0 | -
