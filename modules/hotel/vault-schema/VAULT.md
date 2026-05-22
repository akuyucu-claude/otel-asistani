# Otel Asistanı — Vault Şema Rehberi

Vault, Hermes Agent'ın çalışan belleğidir. Her dosya dört katmandan birine aittir.

## Dört Katman

```
INPUT      → Operatör yazar, agent okur (kimlik, sabit bilgiler)
STATE      → Dış sistemler veya PMS günceller, agent okur
OUTPUT     → Agent yazar, operatör okur (brifing, taslaklar)
LEARNING   → Agent yazar, agent okur (öğrenilen kalıplar)
```

Öğrenme döngüsü:
```
[Dış Sistem / Operatör]
        ↓ INPUT / STATE
   [Hermes Agent]
        ↓ OUTPUT             ← operatör görür, onaylar
   [Vault OUTPUT]
        ↓ (onay tetikler)
   [Vault LEARNING]          ← agent bir sonraki çalıştırmada buradan okur
        ↑ LEARNING
   [Hermes Agent]            ← daha iyi bağlamla, daha iyi taslak
```

---

## Dosya Haritası

### INPUT — Operatör yazar, nadiren değişir

| Dosya | İçerik | Kim günceller |
|-------|--------|---------------|
| `otel.md` | Otel profili, OTA listesi, dil dağılımı | Operatör (onboarding) |
| `otel-faq.md` | Check-in, kahvaltı, park, evcil hayvan kuralları | Operatör |
| `sezon-pattern.md` | Ana sezon, düşük sezon, peak aylar | Operatör |

### STATE — Günlük/Anlık güncellenen canlı veri

| Dosya | İçerik | Kim günceller | Sıklık |
|-------|--------|---------------|--------|
| `doluluk.md` | Bugün/yarın doluluk, ADR, RevPAR, check-in listesi | UC-H1 (PMS'den) | Günlük 07:00 |
| `rate-monitor.md` | OTA fiyatları, parite durumu, ihlal detayı | UC-H3 (OTA API) | 3× / gün |
| `sezon-projeksiyon.md` | 13 haftalık nakit akışı projeksiyonu | UC-H5 | Haftalık |
| `konuklar/` | Bugünkü varışlar, VIP notları | UC-H1, UC-H2 | Günlük |

### OUTPUT — Agent üretir, operatör görür

| Dosya/Klasör | İçerik | Kim yazar | Tetikleyici |
|--------------|--------|-----------|-------------|
| `brifing/<YYYY-MM-DD>.md` | Sabah özet: doluluk + rezervasyonlar + yorumlar | UC-H1 | Cron 07:00 |
| `yorumlar/<review-id>.md` | Yorum + taslak yanıt (onay kuyruğu) | UC-H4 | Yeni yorum |
| `friction-map.md` | Haftalık şikayet kategorileri + trend | UC-H4 | Pazar 19:00 |

### LEARNING — Agent yazar, agent okur (sürekli öğrenme)

| Dosya | İçerik | Nasıl büyür | Etkisi |
|-------|--------|-------------|--------|
| `learning/brand-voice-samples.md` | Onaylı yorum yanıtları | Her onaylanan yanıt eklenir | Daha az edit gereken taslaklar |
| `learning/rate-patterns.md` | OTA ihlal kalıpları + çözümler | Her çözülen ihlalden sonra | Daha hızlı ihlal tespiti + öneri |
| `learning/guest-preferences.md` | Pazar/tekrar konuk tercihleri | Check-out yorumlarından | Kişiselleştirilmiş pre-arrival |

---

## UC → Vault Bağlantısı

| UC | Skill | Okur | Yazar |
|----|-------|------|-------|
| H1 | sabah-patron-brifingi | doluluk.md, rate-monitor.md, yorumlar/ | brifing/YYYY-MM-DD.md |
| H2 | konuk-iletisim | konuklar/, otel-faq.md, guest-preferences.md | konuklar/ |
| H3 | rate-parity-monitor | rate-monitor.md | rate-monitor.md, rate-patterns.md |
| H4 | yorum-yanit-ve-friction-map | yorumlar/, otel-faq.md, brand-voice-samples.md | yorumlar/, friction-map.md, brand-voice-samples.md |
| H5 | sezon-cash-flow | doluluk.md, sezon-pattern.md | sezon-projeksiyon.md |

---

## Onboarding Sırası

1. `otel.md` → otel profilini doldur
2. `otel-faq.md` → kuralları doldur
3. `sezon-pattern.md` → sezon bilgisini gir
4. PMS bağlantısını kur (doluluk.md otomatik dolar)
5. OTA API bağlantısını kur (rate-monitor.md otomatik dolar)
6. 50 geçmiş yorum yanıtı var → `learning/brand-voice-samples.md`'ye elle ekle (isteğe bağlı, öğrenme hızlanır)
