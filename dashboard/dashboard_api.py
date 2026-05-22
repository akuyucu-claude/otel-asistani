#!/usr/bin/env python3
"""
dashboard_api.py — Hermes köprüsü + vault okuyucu
FastAPI, port 7756

Endpoint'ler:
  POST /api/{vertical}/{slug}/trigger/{uc}   → hermes skill tetikle
  GET  /api/{vertical}/{slug}/vault          → vault JSON özeti (dashboard verisi)
  GET  /api/{vertical}/{slug}/status         → son çalışma zamanları

Kullanım:
  pip install fastapi uvicorn pyyaml
  python dashboard_api.py
  # veya production:
  uvicorn dashboard_api:app --host 0.0.0.0 --port 7756
"""

import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.request import Request as UrllibRequest

import yaml
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="CEO Asistanı Dashboard API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # dashboard aynı sunucudan çalışır
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

VAULT_ROOT = Path(os.environ.get("VAULT_ROOT", "/opt"))  # override: VAULT_ROOT=/tmp/ceo-demo
HERMES_BIN = os.environ.get("HERMES_BIN", "hermes")

COMPOSIO_API_KEY = os.environ.get("COMPOSIO_API_KEY", "")
COMPOSIO_BASE = "https://backend.composio.dev"
# App slug → auth_config_id (from composio /api/v3/auth_configs)
COMPOSIO_AUTH_CONFIGS = {
    "gmail": "ac_KJTdSCrFaPkz",
}

# In-memory: pending_connections[connected_account_id] = slug
_pending_connections: dict[str, str] = {}

# UC → Hermes trigger mapping
# Web tarama skill'leri için açık yürütme komutu gerekiyor (skeleton status)
UC_TRIGGERS = {
    # Otel — çekirdek
    "H1": "sabah brifingini hazırla",
    "H2": "rate-parity kontrol et",
    "H3": "yorum tara ve güncelle",
    "H4": "konuk mesajlarını işle",
    "H5": "nakit akış projeksiyonu yap",
    # Otel — web tarama
    "H6": "rakip-fiyat-tarama skill: şimdi tara ve vault/modules/hotel/rakip-fiyatlar.md dosyasına yaz",
    "H7": "hava-durumu-tarama skill: şimdi tara ve vault/modules/hotel/hava-durumu.md dosyasına yaz",
    "H8": "etkinlik-takvimi skill: şimdi tara ve vault/modules/hotel/etkinlik-takvimi.md dosyasına yaz",
    # Acente — çekirdek
    "D1": "__inquiry_fetch__",  # özel: inquiry_fetch.py scripti çalıştırır
    "D2": "quote hazırla",
    "D3": "friction map güncelle",
    "D4": "kur hesapla",
    "D5": "followup gönder",
    "D6": "booking koordinasyonu yap",
    # Acente — web tarama
    "D7": "pazar-haberleri skill: şimdi tara ve vault/modules/acente/piyasa-haberleri.md dosyasına yaz",
    "D8": "rakip-tur-fiyatlari skill: şimdi tara ve vault/modules/acente/rakip-fiyatlar.md dosyasına yaz",
}

# Son çalışma kayıtları (in-memory, yeterli)
_last_run: dict[str, dict] = {}


def _hermes_trigger(slug: str, trigger: str, background: bool = False) -> dict:
    """hermes -p <slug> chat -q '<trigger>' --yolo — vault/ CWD'si /opt/<slug>/ olarak ayarlanır.
    background=True ise Hermes arka planda başlatılır, hemen döner."""
    cmd = [HERMES_BIN, "-p", slug, "chat", "-q", trigger, "--yolo"]
    cwd = str(VAULT_ROOT / slug) if (VAULT_ROOT / slug).exists() else None
    if background:
        # Arka planda başlat — stdout/stderr /dev/null'a, process detach
        try:
            subprocess.Popen(
                cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                cwd=cwd, start_new_session=True,
            )
            return {"ok": True, "stdout": "", "stderr": "", "async": True}
        except FileNotFoundError:
            return {"ok": False, "stdout": "", "stderr": "hermes binary bulunamadı"}
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=180, cwd=cwd
        )
        return {
            "ok": result.returncode == 0,
            "stdout": result.stdout[:2000],
            "stderr": result.stderr[:500] if result.returncode != 0 else "",
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "stdout": "", "stderr": "timeout (180s)"}
    except FileNotFoundError:
        return {"ok": False, "stdout": "", "stderr": "hermes binary bulunamadı"}


def _read_vault_file(vault_path: Path, relative: str) -> str | None:
    """Vault dosyasını oku, yoksa None döndür."""
    f = vault_path / relative
    return f.read_text(encoding="utf-8") if f.exists() else None


def _parse_kv(text: str) -> dict:
    """Basit key: value satırlarını parse et (YAML subset)."""
    result = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("##"):
            continue
        if ":" in line:
            k, _, v = line.partition(":")
            result[k.strip()] = v.strip()
    return result


def _parse_news_items(text: str | None) -> list[dict]:
    """piyasa-haberleri.md'den haber başlıklarını çıkar (### veya **Başlık:** satırları)."""
    if not text:
        return []
    items = []
    lines = text.splitlines()
    i = 0
    current_market = ""
    while i < len(lines):
        line = lines[i].strip()
        # Pazar başlığı (## Almanya, ## İngiltere vb.)
        if line.startswith("## ") and not line.startswith("## Aksiyon") and not line.startswith("## Özet"):
            current_market = line.lstrip("# ").strip()
        # Haber satırı — ### ile başlayan başlık veya **bold** başlık
        elif line.startswith("### ") and not any(x in line for x in ["ADIM", "Vault", "KRİTİK", "Pitfall"]):
            title = line.lstrip("# ").strip()
            # Bir sonraki satırdan kaynak veya özet al
            snippet = ""
            if i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                if next_line and not next_line.startswith("#"):
                    snippet = next_line.lstrip("*- ").strip()[:120]
            if title and "taranacak" not in title.lower() and "bekleniyor" not in title.lower():
                items.append({"pazar": current_market, "baslik": title, "ozet": snippet})
        # Alternatif: **Kaynak:** satırlarından önceki bold text
        elif line.startswith("- **") and ":" not in line[:20]:
            title = line.lstrip("- *").rstrip("*").strip()
            if title and len(title) > 10:
                items.append({"pazar": current_market, "baslik": title, "ozet": ""})
        i += 1
    return items[:6]  # En fazla 6 haber


def _parse_rakip_turler(text: str | None) -> list[dict]:
    """rakip-fiyatlar.md'den tur pozisyon özetlerini çıkar."""
    if not text:
        return []
    items = []
    lines = text.splitlines()
    current_tur = {}
    for line in lines:
        line = line.strip()
        is_tur_heading = (line.startswith("## ") or line.startswith("### ")) and "—" in line
        skip_words = ["Özet", "Strateji", "Mondialité", "Vault", "Cross", "Karşılaştırması", "Platform", "ADIM"]
        if is_tur_heading and not any(x in line for x in skip_words):
            if current_tur.get("ad"):
                items.append(current_tur)
            parts = line.lstrip("# ").split("—")
            kod = parts[0].strip()
            ad = parts[1].strip() if len(parts) > 1 else kod
            current_tur = {"ad": ad, "kod": kod}
        elif "| **Fiyat" in line or "| Fiyat" in line:
            cols = [c.strip() for c in line.split("|") if c.strip()]
            if len(cols) >= 5:
                current_tur["fiyat"] = cols[1]
                current_tur["pozisyon"] = cols[-1].replace("**", "").strip()
    if current_tur.get("ad"):
        items.append(current_tur)
    return items[:5]


# ---------------------------------------------------------------------------
# Otel vault reader
# ---------------------------------------------------------------------------

def _otel_vault_summary(vault_path: Path) -> dict:
    doluluk_raw = _read_vault_file(vault_path, "modules/hotel/doluluk.md")
    rate_raw = _read_vault_file(vault_path, "modules/hotel/rate-monitor.md")
    friction_raw = _read_vault_file(vault_path, "modules/hotel/friction-map.md")
    projeksiyon_raw = _read_vault_file(vault_path, "modules/hotel/sezon-projeksiyon.md")
    rakip_raw = _read_vault_file(vault_path, "modules/hotel/rakip-fiyatlar.md")
    hava_raw = _read_vault_file(vault_path, "modules/hotel/hava-durumu.md")
    etkinlik_raw = _read_vault_file(vault_path, "modules/hotel/etkinlik-takvimi.md")

    doluluk = _parse_kv(doluluk_raw) if doluluk_raw else {}
    rate = _parse_kv(rate_raw) if rate_raw else {}
    rakip = _parse_kv(rakip_raw) if rakip_raw else {}
    hava = _parse_kv(hava_raw) if hava_raw else {}
    etkinlik = _parse_kv(etkinlik_raw) if etkinlik_raw else {}

    # Son brifing bul
    brifing_dir = vault_path / "modules/hotel/brifing"
    last_brifing = None
    if brifing_dir.exists():
        files = sorted(brifing_dir.glob("*.md"), reverse=True)
        if files:
            last_brifing = files[0].read_text(encoding="utf-8")[:1500]

    return {
        "vertical": "otel",
        "doluluk": {
            "bugun_yuzde": doluluk.get("bugun_dolu_oda", "—"),
            "dun_adr": doluluk.get("dun_adr", "—"),
            "dun_revpar": doluluk.get("dun_revpar", "—"),
            "checkin_bugun": doluluk.get("bugun_checkin", "—"),
            "checkout_bugun": doluluk.get("bugun_checkout", "—"),
            "son_guncelleme": doluluk.get("son_guncelleme", "—"),
        },
        "rate_monitor": {
            "ihlal_sayisi": rate.get("ihlal_sayisi", "0"),
            "son_kontrol": rate.get("son_kontrol", "—"),
        },
        "web_data": {
            "rakip": {
                "rakip_medyan": rakip.get("rakip_medyan", "—"),
                "sapma_yuzdesi": rakip.get("sapma_yuzdesi", "—"),
                "durum": rakip.get("durum", "—"),
                "son_tarama": rakip.get("son_tarama", "—"),
            },
            "hava": {
                "uyari_aktif": hava.get("uyari_aktif", "false"),
                "uyari_detay": hava.get("uyari_detay", "—"),
                "son_tarama": hava.get("son_tarama", "—"),
            },
            "etkinlik": {
                "buyuk_etkinlik_uyari": etkinlik.get("buyuk_etkinlik_uyari", "false"),
                "uyari_detay": etkinlik.get("uyari_detay", "—"),
                "son_tarama": etkinlik.get("son_tarama", "—"),
            },
        },
        "last_brifing": last_brifing,
        "friction_raw": friction_raw,
        "projeksiyon_raw": projeksiyon_raw,
    }


# ---------------------------------------------------------------------------
# Acente vault reader
# ---------------------------------------------------------------------------

def _acente_vault_summary(vault_path: Path) -> dict:
    kur_raw = _read_vault_file(vault_path, "modules/acente/kur-takibi.md")
    friction_raw = _read_vault_file(vault_path, "modules/acente/friction-map.md")
    piyasa_raw = _read_vault_file(vault_path, "modules/acente/piyasa-haberleri.md")
    rakip_raw = _read_vault_file(vault_path, "modules/acente/rakip-fiyatlar.md")

    kur = _parse_kv(kur_raw) if kur_raw else {}
    piyasa = _parse_kv(piyasa_raw) if piyasa_raw else {}
    rakip = _parse_kv(rakip_raw) if rakip_raw else {}

    # Aktif inquiry sayısı
    inquiry_dir = vault_path / "modules/acente/inquiries"
    inquiry_count = len(list(inquiry_dir.glob("*.md"))) if inquiry_dir.exists() else 0

    # Bekleyen quote sayısı (durum: bekliyor)
    quote_dir = vault_path / "modules/acente/quotes"
    pending_quotes = []
    if quote_dir.exists():
        for qf in quote_dir.glob("*.md"):
            content = qf.read_text(encoding="utf-8")
            if "durum: bekliyor" in content or "status: pending" in content:
                pending_quotes.append(qf.name)

    # Teyitli booking sayısı
    booked_dir = vault_path / "modules/acente/booked"
    booked_count = len(list(booked_dir.glob("*.md"))) if booked_dir.exists() else 0

    return {
        "vertical": "acente",
        "kur": {
            "eur_try": kur.get("eur_try_bugun", "—"),
            "marj_yuzde": kur.get("ortalama_marj_yuzde", "—"),
            "son_guncelleme": kur.get("son_guncelleme", "—"),
        },
        "pipeline": {
            "inquiry_count": inquiry_count,
            "pending_quotes": len(pending_quotes),
            "pending_quote_ids": pending_quotes[:10],
            "booked_count": booked_count,
        },
        "web_data": {
            "piyasa": {
                "yuksek_oncelik_uyari": piyasa.get("yuksek_oncelik_uyari", "false"),
                "uyari_detay": piyasa.get("uyari_detay", "—"),
                "son_tarama": piyasa.get("son_tarama", "—"),
                "haberler": _parse_news_items(piyasa_raw),
            },
            "rakip": {
                "genel_pozisyon": rakip.get("genel_pozisyon", "—"),
                "oneri": rakip.get("oneri", "—"),
                "son_tarama": rakip.get("son_tarama", "—"),
                "turler": _parse_rakip_turler(rakip_raw),
            },
        },
        "friction_raw": friction_raw,
    }


# ---------------------------------------------------------------------------
# Composio helpers
# ---------------------------------------------------------------------------

def _composio_request(method: str, path: str, body: dict | None = None) -> dict:
    url = f"{COMPOSIO_BASE}{path}"
    data = json.dumps(body).encode() if body else None
    req = UrllibRequest(url, data=data, method=method)
    req.add_header("x-api-key", COMPOSIO_API_KEY)
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "curl/8.5.0")
    with urlopen(req, timeout=15) as resp:
        return json.loads(resp.read())


def _composio_execute(action: str, connected_account_id: str, params: dict) -> dict:
    return _composio_request("POST", f"/api/v2/actions/{action}/execute", {
        "connectedAccountId": connected_account_id,
        "input": params,
    })


def _connector_path(vault_path: Path, app: str) -> Path:
    return vault_path / "connectors" / f"{app}.json"


def _load_connector(vault_path: Path, app: str) -> dict | None:
    p = _connector_path(vault_path, app)
    if p.exists():
        return json.loads(p.read_text())
    return None


def _save_connector(vault_path: Path, app: str, data: dict):
    p = _connector_path(vault_path, app)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2))


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

# Web tarama ve email UC'leri arka planda çalışır (uzun sürebilir)
_ASYNC_UCS = {"H6", "H7", "H8", "D7", "D8", "D1"}

_INQUIRY_FETCH_SCRIPT = Path(__file__).parent / "inquiry_fetch.py"


def _inquiry_fetch_trigger(slug: str) -> dict:
    """inquiry_fetch.py scriptini arka planda çalıştır."""
    cmd = ["python3", str(_INQUIRY_FETCH_SCRIPT), slug]
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    return {"ok": True, "stdout": "", "stderr": "", "async": True}


@app.post("/api/{vertical}/{slug}/trigger/{uc}")
async def trigger_uc(vertical: str, slug: str, uc: str):
    """UC'yi tetikle — Hermes skill çalıştır.
    Web tarama ve email UC'leri (H6/H7/H8/D7/D8/D1) arka planda başlatılır, anında döner."""
    trigger = UC_TRIGGERS.get(uc.upper())
    if not trigger:
        raise HTTPException(status_code=400, detail=f"Bilinmeyen UC: {uc}")

    # D1 — email inquiry fetch: özel script kullanır
    if trigger == "__inquiry_fetch__":
        result = _inquiry_fetch_trigger(slug)
        is_async = True
    else:
        is_async = uc.upper() in _ASYNC_UCS
        result = _hermes_trigger(slug, trigger, background=is_async)

    key = f"{slug}/{uc}"
    _last_run[key] = {
        "uc": uc,
        "trigger": trigger,
        "at": datetime.now().isoformat(),
        "ok": result["ok"],
        "async": is_async,
    }

    return {
        "slug": slug,
        "uc": uc,
        "trigger": trigger,
        "result": result,
        "async": is_async,
        "ran_at": _last_run[key]["at"],
    }


@app.get("/api/{vertical}/{slug}/vault")
async def get_vault(vertical: str, slug: str):
    """Vault özetini JSON olarak döndür — dashboard bu endpoint'i kullanır."""
    vault_path = VAULT_ROOT / slug / "vault"
    if not vault_path.exists():
        # Dev/demo modu: vault yoksa placeholder döndür
        return {"slug": slug, "vertical": vertical, "demo": True, "data": {}}

    if vertical == "otel":
        data = _otel_vault_summary(vault_path)
    elif vertical == "acente":
        data = _acente_vault_summary(vault_path)
    else:
        raise HTTPException(status_code=400, detail=f"Bilinmeyen vertical: {vertical}")

    return {"slug": slug, "vertical": vertical, "demo": False, "data": data}


@app.get("/api/{vertical}/{slug}/status")
async def get_status(vertical: str, slug: str):
    """Son skill çalışma zamanlarını döndür."""
    runs = {k: v for k, v in _last_run.items() if k.startswith(f"{slug}/")}
    vault_path = VAULT_ROOT / slug / "vault"
    return {
        "slug": slug,
        "vertical": vertical,
        "vault_exists": vault_path.exists(),
        "hermes_profile": Path.home() / ".hermes" / "profiles" / slug,
        "last_runs": runs,
    }


@app.get("/health")
async def health():
    return {"ok": True, "ts": datetime.now().isoformat()}


@app.post("/api/{vertical}/{slug}/connect/{app}/initiate")
async def initiate_connection(vertical: str, slug: str, app: str, request: Request):
    """Composio link URL'ini server-side oluştur ve tarayıcıya döndür (CORS bypass)."""
    auth_config_id = COMPOSIO_AUTH_CONFIGS.get(app)
    if not auth_config_id:
        raise HTTPException(status_code=400, detail=f"Bilinmeyen app: {app}")
    if not COMPOSIO_API_KEY:
        raise HTTPException(status_code=500, detail="COMPOSIO_API_KEY eksik")

    # Callback URL'ini istek host'undan türet
    base = f"{request.url.scheme}://{request.url.netloc}"
    redirect_url = f"{base}/auth/callback?slug={slug}&app={app}"

    try:
        data = _composio_request("POST", "/api/v3/connected_accounts/link", {
            "auth_config_id": auth_config_id,
            "user_id": slug,
            "redirect_url": redirect_url,
        })
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Composio hatası: {e}")

    ca_id = data.get("connected_account_id", "")
    vault_path = VAULT_ROOT / slug / "vault"
    _save_connector(vault_path, app, {
        "connected_account_id": ca_id,
        "user_id": slug,
        "app": app,
        "saved_at": datetime.now().isoformat(),
        "status": "PENDING",
    })
    return {"redirect_url": data.get("redirect_url"), "connected_account_id": ca_id}


@app.get("/auth/callback")
async def auth_callback(slug: str = "", app: str = ""):
    """Composio OAuth tamamlandıktan sonra buraya döner."""
    if not slug or not app:
        return HTMLResponse("<h3>Hata: slug veya app parametresi eksik.</h3>", status_code=400)

    vault_path = VAULT_ROOT / slug / "vault"
    existing = _load_connector(vault_path, app) or {}
    existing["status"] = "ACTIVE"
    existing["connected_at"] = datetime.now().isoformat()

    # Composio'dan bağlı hesap bilgilerini çek (email için)
    ca_id = existing.get("connected_account_id", "")
    if ca_id and COMPOSIO_API_KEY:
        try:
            info = _composio_request("GET", f"/api/v3/connected_accounts/{ca_id}")
            email = (info.get("data", {}) or {}).get("userInfo", {}).get("email", "")
            if email:
                existing["email"] = email
        except Exception:
            pass

    _save_connector(vault_path, app, existing)
    email = existing.get("email", "")
    return HTMLResponse(f"""
<html><body style="font-family:sans-serif;padding:40px;background:#0f1117;color:#e0e0e0">
  <h2 style="color:#4ade80">✓ Gmail Bağlantısı Başarılı</h2>
  <p>{email or slug} hesabı bağlandı.</p>
  <p style="font-size:12px;color:#888">Bu pencereyi kapatabilirsiniz.</p>
  <script>setTimeout(()=>window.close(),3000)</script>
</body></html>""")


@app.get("/api/{vertical}/{slug}/connect/{app}/status")
async def connect_status(vertical: str, slug: str, app: str):
    """Vault'tan bağlantı durumunu döndür; Composio'dan canlı sorgula."""
    vault_path = VAULT_ROOT / slug / "vault"
    connector = _load_connector(vault_path, app)
    if not connector:
        return {"slug": slug, "app": app, "status": "not_connected"}

    # Composio'dan canlı durum sorgula (vault PENDING ise güncelle)
    ca_id = connector.get("connected_account_id", "")
    if ca_id and COMPOSIO_API_KEY and connector.get("status") != "ACTIVE":
        try:
            info = _composio_request("GET", f"/api/v3/connected_accounts/{ca_id}")
            live_status = (info.get("data", {}) or {}).get("status") or info.get("status", "")
            if live_status == "ACTIVE":
                connector["status"] = "ACTIVE"
                connector["connected_at"] = datetime.now().isoformat()
                # email bilgisi varsa çek
                email = (info.get("data", {}) or {}).get("userInfo", {}).get("email", "")
                if email:
                    connector["email"] = email
                _save_connector(vault_path, app, connector)
        except Exception:
            pass

    return {
        "slug": slug,
        "app": app,
        "status": connector.get("status", "not_connected").lower(),
        "email": connector.get("email", ""),
        "connected_at": connector.get("connected_at", connector.get("saved_at", "")),
    }


# StaticFiles — tüm API route'larından SONRA mount et
# STATIC_DIR env ile override edilebilir (prod: /opt/ceo-assistani/dashboard)
_static_dir = Path(os.environ.get("STATIC_DIR", Path(__file__).parent))
if _static_dir.exists():
    app.mount("/", StaticFiles(directory=str(_static_dir), html=True), name="ui")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7756, reload=False)
