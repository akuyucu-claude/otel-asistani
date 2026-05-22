# Marka Sesi Örnekleri — Onaylı Yorum Yanıtları

# KATMAN: learning
# KİM YAZAR: yorum-yanit-ve-friction-map (UC-H4) — sahip onaylayınca otomatik ekler
# KİM OKUR: yorum-yanit-ve-friction-map — yeni yanıt üretirken style bağlamı
# AMAÇ: Agent'ın zaman içinde otelin marka sesini öğrenmesi
#
# Öğrenme döngüsü:
#   1. Agent yanıt taslağı üretir
#   2. Sahip onaylar (veya minimal düzenleyip onaylar)
#   3. Onaylanan yanıt bu dosyaya eklenir (agent tarafından)
#   4. Sonraki yanıt üretiminde bu dosya bağlam olarak okunur
#   5. Agent, otele özgü ton/ifade kalıplarını iter iter öğrenir
#
# KVKK: Konuk adları kısaltılır (A. Müller), oda numaraları silinir.

---

## Stilin Özü

# Agent bu bölümü okuyarak yanıt üretir.
# Sahip veya operatör manuel olarak düzenleyebilir.

ton: REPLACE_ME  # örn: "sıcak ama profesyonel, aşırı resmi değil"
imza: REPLACE_ME  # örn: "Saygılarımızla, [Otel Adı] Ekibi"
kaçınılacaklar: REPLACE_ME  # örn: "klişe özür ifadeleri, aşırı uzun paragraflar"

---

## Onaylı Örnekler

# Her örnek şu formatta:
#
# ### ÖRNEK-001
# tarih: YYYY-MM-DD
# platform: Google | Booking | TripAdvisor
# yorum_dili: TR | EN | DE | RU
# yorum_tonu: olumlu | olumsuz | karışık
# edit_sayisi: 0  # sahip kaç edit yaptı (0 = mükemmel ilk taslak)
# anahtar_temalar: [Wi-Fi, kahvaltı, personel]
#
# **Yorum özeti:** ...
# **Onaylanan yanıt:** ...

REPLACE_ME
