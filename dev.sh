#!/usr/bin/env bash
# dev.sh — CEO Asistanı lokal geliştirme ortamı
# Kullanım: ./dev.sh
#
# Ne yapar:
#   1. Dashboard API'yi mock vault ile port 7756'da başlatır
#   2. Dashboard HTML'lerini port 7755'te serve eder (zaten açıksa atlar)

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DEMO_VAULT="/tmp/ceo-demo"

# ── Renk kodları ──────────────────────────────────────────────
GRN='\033[0;32m'; YEL='\033[0;33m'; CYN='\033[0;36m'; RST='\033[0m'

echo -e "${CYN}━━━ CEO Asistanı — Dev Ortamı ━━━${RST}"

# ── 1. Demo vault var mı kontrol et ──────────────────────────
if [ ! -d "$DEMO_VAULT/acente-demo/vault" ]; then
  echo -e "${YEL}⚠  Demo vault bulunamadı: $DEMO_VAULT${RST}"
  echo "   Çalıştır: cd $SCRIPT_DIR && bash scripts/seed-demo-vault.sh"
  exit 1
fi
echo -e "${GRN}✓  Demo vault:${RST} $DEMO_VAULT"

# ── 2. Python bağımlılıkları ──────────────────────────────────
if ! python3 -c "import fastapi, uvicorn, yaml" 2>/dev/null; then
  echo -e "${YEL}→  Bağımlılıklar kuruluyor…${RST}"
  pip3 install -q fastapi uvicorn pyyaml
fi

# ── 3. Dashboard API başlat ───────────────────────────────────
API_PID_FILE="/tmp/ceo-dashboard-api.pid"
if [ -f "$API_PID_FILE" ] && kill -0 "$(cat $API_PID_FILE)" 2>/dev/null; then
  echo -e "${GRN}✓  Dashboard API zaten çalışıyor${RST} (port 7756)"
else
  echo -e "${CYN}→  Dashboard API başlatılıyor (port 7756)…${RST}"
  VAULT_ROOT="$DEMO_VAULT" HERMES_BIN="echo" \
    python3 -m uvicorn dashboard.dashboard_api:app \
      --host 127.0.0.1 --port 7756 --reload \
      --app-dir "$SCRIPT_DIR" \
      > /tmp/ceo-api.log 2>&1 &
  echo $! > "$API_PID_FILE"
  sleep 1
  if kill -0 "$(cat $API_PID_FILE)" 2>/dev/null; then
    echo -e "${GRN}✓  API başladı${RST} → http://localhost:7756/health"
  else
    echo -e "\033[0;31m✗  API başlatılamadı. Log: /tmp/ceo-api.log${RST}"
    cat /tmp/ceo-api.log
    exit 1
  fi
fi

# ── 4. Dashboard HTML sunucusu ────────────────────────────────
if lsof -ti:7755 > /dev/null 2>&1; then
  echo -e "${GRN}✓  Dashboard zaten çalışıyor${RST} (port 7755)"
else
  echo -e "${CYN}→  Dashboard sunucusu başlatılıyor (port 7755)…${RST}"
  python3 -m http.server 7755 --directory "$SCRIPT_DIR/dashboard" \
    > /tmp/ceo-dashboard.log 2>&1 &
  echo -e "${GRN}✓  Dashboard başladı${RST}"
fi

# ── 5. Özet ──────────────────────────────────────────────────
echo ""
echo -e "${CYN}━━━ Erişim URL'leri ━━━━━━━━━━━━━━━━━━━━━━━━━━━${RST}"
echo -e "  Otel    → ${GRN}http://localhost:7755/index-otel.html${RST}"
echo -e "  Acente  → ${GRN}http://localhost:7755/index-acente.html${RST}"
echo -e "  API     → ${GRN}http://localhost:7756/health${RST}"
echo -e "  API Log → /tmp/ceo-api.log"
echo ""
echo -e "  Durdurmak için: ${YEL}kill \$(cat /tmp/ceo-dashboard-api.pid)${RST}"
echo -e "${CYN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RST}"
