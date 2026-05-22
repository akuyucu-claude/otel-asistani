#!/usr/bin/env bash
# deploy.sh — CEO Asistanı dashboard'ını Hetzner'e deploy et
# Kullanım: ./deploy.sh

set -e

SERVER="root@91.98.171.251"
SSH_KEY="$HOME/.ssh/uaol_deploy"
REMOTE_DIR="/opt/ceo-assistani"

GRN='\033[0;32m'; YEL='\033[0;33m'; CYN='\033[0;36m'; RST='\033[0m'

echo -e "${CYN}━━━ CEO Asistanı Deploy ━━━${RST}"

# ── 1. Dosyaları kopyala ──────────────────────────────────────
echo -e "${CYN}→  Dosyalar kopyalanıyor…${RST}"
ssh -i "$SSH_KEY" "$SERVER" "mkdir -p $REMOTE_DIR/dashboard"

rsync -az --delete \
  -e "ssh -i $SSH_KEY" \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  dashboard/dashboard_api.py \
  dashboard/index-otel.html \
  dashboard/index-acente.html \
  "$SERVER:$REMOTE_DIR/dashboard/"

echo -e "${GRN}✓  Dosyalar kopyalandı${RST}"

# ── 2. Sunucuda bağımlılıkları kur ───────────────────────────
echo -e "${CYN}→  Python bağımlılıkları kuruluyor…${RST}"
ssh -i "$SSH_KEY" "$SERVER" \
  "pip3 install -q fastapi uvicorn pyyaml 'python-multipart' 2>&1 | tail -2"
echo -e "${GRN}✓  Bağımlılıklar hazır${RST}"

# ── 3. systemd servisini kur ──────────────────────────────────
echo -e "${CYN}→  systemd servisi kuruluyor…${RST}"
ssh -i "$SSH_KEY" "$SERVER" bash << 'ENDSSH'
cat > /etc/systemd/system/ceo-dashboard.service << 'EOF'
[Unit]
Description=CEO Asistani Dashboard API
After=network.target

[Service]
User=root
WorkingDirectory=/opt/ceo-assistani/dashboard
Environment=VAULT_ROOT=/opt
Environment=STATIC_DIR=/opt/ceo-assistani/dashboard
ExecStart=/usr/local/bin/uvicorn dashboard_api:app --host 0.0.0.0 --port 7756
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable ceo-dashboard
systemctl restart ceo-dashboard
sleep 2
systemctl is-active ceo-dashboard
ENDSSH
echo -e "${GRN}✓  systemd servisi aktif${RST}"

# ── 4. Firewall 7756 portunu aç ───────────────────────────────
echo -e "${CYN}→  Port 7756 açılıyor…${RST}"
ssh -i "$SSH_KEY" "$SERVER" \
  "ufw allow 7756/tcp 2>/dev/null || iptables -I INPUT -p tcp --dport 7756 -j ACCEPT 2>/dev/null; echo ok"

# ── 5. Health check ───────────────────────────────────────────
echo -e "${CYN}→  Health check…${RST}"
sleep 1
HTTP=$(curl -s -o /dev/null -w "%{http_code}" http://91.98.171.251:7756/health)
if [ "$HTTP" = "200" ]; then
  echo -e "${GRN}✓  API canlı (HTTP 200)${RST}"
else
  echo -e "${YEL}⚠  API yanıt kodu: $HTTP — log: ssh -i $SSH_KEY $SERVER journalctl -u ceo-dashboard -n 20${RST}"
fi

echo ""
echo -e "${CYN}━━━ Erişim URL'leri ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RST}"
echo -e "  Otel    → ${GRN}http://91.98.171.251:7756/index-otel.html${RST}"
echo -e "  Acente  → ${GRN}http://91.98.171.251:7756/index-acente.html${RST}"
echo -e "  Health  → ${GRN}http://91.98.171.251:7756/health${RST}"
echo -e "${CYN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RST}"
