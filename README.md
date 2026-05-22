# 🏨 Otel Asistanı

> Hermes-powered AI agent for boutique hotels & apart otelleri

Otel Asistanı, küçük ve orta ölçekli otellerin günlük operasyonlarını otomatikleştiren bir AI agent platformudur.

## Yetenekler

| UC | Skill | Açıklama |
|----|-------|----------|
| D1 | `sabah-patron-brifingi` | Günlük doluluk + hava + rakip özeti |
| D2 | `yorum-yanit-ve-friction-map` | Google/Booking yorum analizi + yanıt taslağı |
| D3 | `rate-parity-monitor` | OTA fiyat pariteleri + kanal tutarsızlıkları |
| D4 | `konuk-iletisim` | WhatsApp/mail misafir mesajları |
| D5 | `sezon-cash-flow` | Sezonsal nakit akış projeksiyonu |
| D6 | `rakip-fiyat-tarama` | GetYourGuide / Booking rakip fiyatları |
| D7 | `hava-durumu-tarama` | Haftalık hava + etkinlik takvimi |

## Kurulum

```bash
# 1. Hermes'i kur
bash deploy/install_hermes.sh

# 2. Müşteri profili oluştur
bash deploy/setup_customer.sh <slug>

# 3. Dashboard başlat
cd dashboard && uvicorn dashboard_api:app --port 7756
```

## Yapı

```
modules/hotel/         # Otel vertical modülü
distributions/         # Dağıtım konfigürasyonları
dashboard/             # FastAPI API + HTML dashboard
core/                  # Paylaşılan skill'ler
deploy/                # Kurulum scriptleri
```

## Demo

Canlı demo: `http://<your-server>:7756/index.html`

---
Built with [Hermes Agent Platform](https://github.com/akuyucu-claude/ceo-asistani)
