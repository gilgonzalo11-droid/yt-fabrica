"""Google OAuth 2.0 (PKCE + Loopback), YouTube Analytics & Private Draft Uploader.

Human-in-the-loop safety invariant: NEVER auto-publishes videos as ``public``.
All API uploads are strictly constrained to ``private`` (draft) or ``unlisted``.
"""

from __future__ import annotations

import base64
import concurrent.futures
import hashlib
import http.server
import json
import os
import re
import secrets
import threading
import time
import urllib.parse
import webbrowser
from datetime import date, datetime, timedelta, timezone

import requests

import media_tools

D = os.path.dirname(os.path.abspath(__file__))
WORK_DIR = os.path.join(D, "work")
ENV_PATH = os.path.join(D, ".env")
CLIENT_SECRET_JSON_PATH = os.path.join(WORK_DIR, "youtube_client_secret.json")
TOKEN_JSON_PATH = os.path.join(WORK_DIR, "youtube_oauth_token.json")
CHANNEL_PROFILE_PATH = os.path.join(WORK_DIR, "youtube_channel_profile.json")

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
YT_CHANNELS_URL = "https://www.googleapis.com/youtube/v3/channels"
YT_PLAYLIST_ITEMS_URL = "https://www.googleapis.com/youtube/v3/playlistItems"
YT_VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"
YT_ANALYTICS_URL = "https://youtubeanalytics.googleapis.com/v2/reports"
YT_UPLOAD_INIT_URL = "https://www.googleapis.com/upload/youtube/v3/videos"

SCOPES = (
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.upload",
)

DEFAULT_DASHBOARD_CALLBACK_URL = "http://127.0.0.1:5055/api/youtube/oauth/callback"

_FLOW_LOCK = threading.Lock()
_FLOW_STATE: dict = {"in_progress": False, "error": "", "auth_url": "", "updated_at": ""}
_ACTIVE_SESSION: dict = {}


def _is_valid_client_id(cid: str) -> bool:
    val = str(cid or "").strip()
    if not val or any(ch.isspace() for ch in val):
        return False
    if val.startswith("GOCSPX-"):
        return False
    return True


def _is_valid_client_secret(csec: str, cid: str = "") -> bool:
    val = str(csec or "").strip()
    if not val or any(ch.isspace() for ch in val):
        return False
    if val == str(cid or "").strip() or val.endswith(".apps.googleusercontent.com"):
        return False
    return True


def _read_env() -> dict[str, str]:
    vals: dict[str, str] = {}
    if not os.path.isfile(ENV_PATH):
        return vals
    try:
        with open(ENV_PATH, encoding="utf-8-sig") as fh:
            for raw in fh:
                ln = raw.strip()
                if not ln or ln.startswith("#") or "=" not in ln:
                    continue
                k, v = ln.split("=", 1)
                vals[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return vals


def _read_json(path: str, default=None):
    if not os.path.isfile(path) or os.path.getsize(path) <= 0:
        return default
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def load_oauth_client_config() -> dict:
    """Resolve validated client_id and client_secret from JSON file, .env, or env vars."""
    data = _read_json(CLIENT_SECRET_JSON_PATH, {})
    block = {}
    client_type = "env"
    if isinstance(data, dict):
        if isinstance(data.get("installed"), dict):
            block = data["installed"]
            client_type = "installed"
        elif isinstance(data.get("web"), dict):
            block = data["web"]
            client_type = "web"
        else:
            block = data

    env = _read_env()
    raw_cid = str(
        block.get("client_id")
        or env.get("YOUTUBE_OAUTH_CLIENT_ID")
        or env.get("GOOGLE_OAUTH_CLIENT_ID")
        or os.environ.get("YOUTUBE_OAUTH_CLIENT_ID")
        or os.environ.get("GOOGLE_OAUTH_CLIENT_ID")
        or ""
    ).strip()
    cid = raw_cid if _is_valid_client_id(raw_cid) else ""

    raw_csec = str(
        block.get("client_secret")
        or env.get("YOUTUBE_OAUTH_CLIENT_SECRET")
        or env.get("GOOGLE_OAUTH_CLIENT_SECRET")
        or os.environ.get("YOUTUBE_OAUTH_CLIENT_SECRET")
        or os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET")
        or ""
    ).strip()
    secret_issue = ""
    if raw_csec and not _is_valid_client_secret(raw_csec, cid):
        csec = ""
        secret_issue = "El valor guardado en Client Secret era un Client ID, no un secreto válido (GOCSPX-...)."
    else:
        csec = raw_csec

    redirect_override = str(
        env.get("YOUTUBE_OAUTH_REDIRECT_URI") or os.environ.get("YOUTUBE_OAUTH_REDIRECT_URI") or ""
    ).strip()
    redirect_uris = block.get("redirect_uris") if isinstance(block.get("redirect_uris"), list) else []
    return {
        "client_id": cid,
        "client_secret": csec,
        "client_type": client_type,
        "redirect_uris": [str(u).strip() for u in redirect_uris if str(u).strip()],
        "redirect_uri_override": redirect_override,
        "secret_issue": secret_issue,
    }


def _validate_loopback_redirect_uri(uri: str) -> str:
    val = str(uri or "").strip()
    if not val:
        return ""
    parsed = urllib.parse.urlparse(val)
    if parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost"):
        raise ValueError(
            "La URI de redireccionamiento local debe empezar con http://127.0.0.1... o http://localhost..."
        )
    if parsed.hostname == "localhost" and parsed.port == 5055:
        raise ValueError(
            "El servidor corre en 127.0.0.1:5055. Usá http://127.0.0.1:5055/api/youtube/oauth/callback "
            "u otro puerto si usás localhost (ej. http://localhost:8080/callback)."
        )
    return val


def _save_env_updates(actualizaciones: dict[str, str]) -> None:
    ruta = os.path.join(D, ".env")
    nuevas: dict[str, str] = {}
    for clave, valor in actualizaciones.items():
        val = str(valor or "").strip()
        if "\n" in val or "\r" in val:
            raise ValueError(f"El valor de {clave} no puede contener saltos de línea.")
        nuevas[clave] = val
    lineas: list[str] = []
    reemplazadas: set[str] = set()
    try:
        with open(ruta, encoding="utf-8-sig") as f:
            for linea in f.read().splitlines():
                clave = linea.split("=", 1)[0].strip() if "=" in linea else None
                if clave in nuevas:
                    if clave not in reemplazadas:
                        lineas.append(f"{clave}={nuevas[clave]}")
                        reemplazadas.add(clave)
                else:
                    lineas.append(linea)
    except OSError:
        pass
    for clave, val in nuevas.items():
        if clave not in reemplazadas:
            lineas.append(f"{clave}={val}")
    temporal = ruta + ".tmp"
    with open(temporal, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lineas).rstrip() + "\n")
    os.replace(temporal, ruta)


def save_oauth_credentials(
    client_id: str = "",
    client_secret: str = "",
    client_json_bytes: bytes | None = None,
    redirect_uri: str | None = None,
) -> dict:
    """Save OAuth client JSON file or client_id/client_secret/redirect_uri inside work/ and .env."""

    # Support pasting raw Google JSON text directly into the secret input field.
    if not client_json_bytes and str(client_secret or "").strip().startswith("{"):
        client_json_bytes = str(client_secret).strip().encode("utf-8")
        client_secret = ""

    os.makedirs(WORK_DIR, exist_ok=True)
    if client_json_bytes:
        try:
            parsed = json.loads(client_json_bytes.decode("utf-8-sig"))
        except Exception as exc:
            raise ValueError("El archivo JSON de credenciales OAuth no es válido.") from exc
        block = parsed.get("installed") or parsed.get("web") or parsed
        if not isinstance(block, dict) or not block.get("client_id"):
            raise ValueError("El JSON debe incluir client_id (formato instalado/web de Google Cloud).")
        media_tools.atomic_write_json(CLIENT_SECRET_JSON_PATH, parsed, indent=2)
        client_id = str(block.get("client_id") or "").strip()
        client_secret = str(block.get("client_secret") or "").strip()

    cid_clean = str(client_id or "").strip()
    csec_clean = str(client_secret or "").strip()

    if cid_clean and not _is_valid_client_id(cid_clean):
        raise ValueError("El valor ingresado como Client ID parece ser un Client Secret (GOCSPX-...).")
    if csec_clean and not _is_valid_client_secret(csec_clean, cid_clean or load_oauth_client_config()["client_id"]):
        raise ValueError(
            "Pegaste un Client ID (*.apps.googleusercontent.com) en lugar del Client Secret. "
            "En Google Cloud Console copiá el 'Secreto de cliente' (empieza con GOCSPX-...) o cargá el JSON."
        )

    updates: dict[str, str] = {}
    if cid_clean:
        updates["YOUTUBE_OAUTH_CLIENT_ID"] = cid_clean
        updates["GOOGLE_OAUTH_CLIENT_ID"] = cid_clean
    if csec_clean:
        updates["YOUTUBE_OAUTH_CLIENT_SECRET"] = csec_clean
        updates["GOOGLE_OAUTH_CLIENT_SECRET"] = csec_clean
    if redirect_uri is not None:
        updates["YOUTUBE_OAUTH_REDIRECT_URI"] = _validate_loopback_redirect_uri(redirect_uri)
    if updates:
        _save_env_updates(updates)
        for k, v in updates.items():
            os.environ[k] = v
    return get_oauth_status()


def _mask_client_id(cid: str) -> str:
    if not cid or len(cid) < 12:
        return cid
    return f"{cid[:8]}…{cid[-28:]}"


def get_oauth_status() -> dict:
    """Return masked OAuth client configuration & live connection state."""
    cfg = load_oauth_client_config()
    tok = _read_json(TOKEN_JSON_PATH, {}) or {}
    if not isinstance(tok, dict):
        tok = {}
    connected = bool(tok.get("refresh_token") or (tok.get("access_token") and float(tok.get("expires_at", 0)) > time.time()))
    with _FLOW_LOCK:
        if _ACTIVE_SESSION and _FLOW_STATE.get("in_progress"):
            if time.time() - float(_ACTIVE_SESSION.get("created_at", 0)) > 300:
                _FLOW_STATE["in_progress"] = False
                _FLOW_STATE["error"] = "Tiempo de autorización OAuth agotado. Intentá conectar de nuevo."
                _ACTIVE_SESSION.clear()
        flow_copy = dict(_FLOW_STATE)
    effective_uri = cfg["redirect_uri_override"] or _choose_web_redirect_uri(cfg) or DEFAULT_DASHBOARD_CALLBACK_URL
    return {
        "has_client_id": bool(cfg["client_id"]),
        "has_client_secret": bool(cfg["client_secret"]),
        "configured": bool(cfg["client_id"] and cfg["client_secret"]),
        "client_id": cfg["client_id"],
        "client_id_masked": _mask_client_id(cfg["client_id"]),
        "client_type": cfg["client_type"],
        "secret_issue": cfg["secret_issue"],
        "redirect_uri_hint": effective_uri,
        "redirect_uri_custom": cfg["redirect_uri_override"],
        "connected": connected,
        "channel_id": str(tok.get("channel_id") or ""),
        "channel_title": str(tok.get("channel_title") or ""),
        "expires_at": float(tok.get("expires_at") or 0),
        "flow": flow_copy,
    }


def _pkce_pair() -> tuple[str, str]:
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode("ascii")
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def _fetch_basic_channel(access_token: str) -> dict:
    resp = requests.get(
        YT_CHANNELS_URL,
        params={"part": "snippet,statistics", "mine": "true"},
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=10,
    )
    resp.raise_for_status()
    items = resp.json().get("items") or []
    if not items:
        return {}
    ch = items[0]
    snip = ch.get("snippet") or {}
    stats = ch.get("statistics") or {}
    return {
        "channel_id": str(ch.get("id") or ""),
        "channel_title": str(snip.get("title") or ""),
        "subscribers": int(stats.get("subscriberCount", 0) or 0),
        "views_total": int(stats.get("viewCount", 0) or 0),
        "videos_total": int(stats.get("videoCount", 0) or 0),
    }


def _render_callback_page(ok: bool, title: str, detail: str = "") -> str:
    from html import escape as _esc
    accent = "#00F5D4" if ok else "#FF6B6B"
    safe_title = _esc(str(title or ""))
    safe_detail = _esc(str(detail or ""))
    script = (
        "<script>try{if(window.opener){"
        "['http://127.0.0.1:5055','http://localhost:5055'].forEach(function(orig){"
        "try{window.opener.postMessage({type:'reinicia_yt_oauth',ok:true},orig);}catch(_e){}"
        "});}}catch(e){}</script>"
        if ok
        else ""
    )
    return (
        "<!doctype html><html lang='es'><head><meta charset='utf-8'>"
        "<title>Reinicia Studio · YouTube OAuth</title>"
        "<style>body{margin:0;background:#070A0F;color:#E6EDF3;font-family:system-ui,-apple-system,sans-serif;"
        "display:flex;align-items:center;justify-content:center;min-height:100vh;padding:24px;}"
        ".card{max-width:520px;background:#0D131D;border:1px solid #1E293B;border-radius:18px;padding:28px;text-align:center;}"
        f"h2{{margin:0 0 10px;color:{accent};font-size:22px;}}p{{margin:0;color:#9FB0C3;font-size:14px;line-height:1.5;}}</style>"
        f"</head><body><div class='card'><h2>{safe_title}</h2><p>{safe_detail}</p></div>{script}</body></html>"
    )


def complete_oauth_callback(code: str = "", state: str = "", error: str = "") -> tuple[bool, str]:
    """Complete OAuth PKCE code exchange cleanly for either Flask or loopback callback."""
    with _FLOW_LOCK:
        sess = dict(_ACTIVE_SESSION)

    if error:
        msg = f"Google OAuth cancelado/rechazado: {error}"
        with _FLOW_LOCK:
            _FLOW_STATE.update({"in_progress": False, "error": msg, "updated_at": datetime.now().strftime("%H:%M:%S")})
            _ACTIVE_SESSION.clear()
        return False, _render_callback_page(False, "Autorización cancelada", f"{msg}. Cerrá esta pestaña e intentá de nuevo.")

    if not sess or state != sess.get("state") or not code:
        msg = "Estado OAuth inválido, expirado o código faltante."
        with _FLOW_LOCK:
            _FLOW_STATE.update({"in_progress": False, "error": msg, "updated_at": datetime.now().strftime("%H:%M:%S")})
        return False, _render_callback_page(False, "Error de validación OAuth", "Volvé a Reinicia Studio y presioná Conectar Canal (OAuth) otra vez.")

    try:
        tok_resp = requests.post(
            GOOGLE_TOKEN_URL,
            data={
                "client_id": sess["client_id"],
                "client_secret": sess["client_secret"],
                "code": code,
                "code_verifier": sess["verifier"],
                "grant_type": "authorization_code",
                "redirect_uri": sess["redirect_uri"],
            },
            timeout=15,
        )
        tok_data = tok_resp.json()
        if not tok_resp.ok or not tok_data.get("access_token"):
            raise RuntimeError(
                tok_data.get("error_description")
                or tok_data.get("error")
                or f"HTTP {tok_resp.status_code}"
            )
        ch_info = {}
        try:
            ch_info = _fetch_basic_channel(tok_data["access_token"])
        except Exception:
            pass
        bundle = {
            "access_token": tok_data["access_token"],
            "refresh_token": tok_data.get("refresh_token", ""),
            "token_type": tok_data.get("token_type", "Bearer"),
            "scope": tok_data.get("scope", " ".join(SCOPES)),
            "expires_at": time.time() + float(tok_data.get("expires_in", 3600)),
            "channel_id": ch_info.get("channel_id", ""),
            "channel_title": ch_info.get("channel_title", ""),
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        os.makedirs(WORK_DIR, exist_ok=True)
        media_tools.atomic_write_json(TOKEN_JSON_PATH, bundle, indent=2)
        with _FLOW_LOCK:
            _FLOW_STATE.update({"in_progress": False, "error": "", "updated_at": datetime.now().strftime("%H:%M:%S")})
            _ACTIVE_SESSION.clear()
        ch_label = ch_info.get("channel_title") or ch_info.get("channel_id") or "tu canal de YouTube"
        return True, _render_callback_page(
            True,
            "Canal YouTube conectado",
            f"Conectado correctamente a <b>{ch_label}</b>. La sesión quedó guardada; ya podés volver a Reinicia Studio.",
        )
    except Exception as exc:
        msg = str(exc)
        with _FLOW_LOCK:
            _FLOW_STATE.update({"in_progress": False, "error": msg, "updated_at": datetime.now().strftime("%H:%M:%S")})
            _ACTIVE_SESSION.clear()
        return False, _render_callback_page(False, "No se pudo completar OAuth", msg)


def _choose_web_redirect_uri(cfg: dict) -> str | None:
    for uri in cfg.get("redirect_uris") or []:
        parsed = urllib.parse.urlparse(uri)
        if parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost"):
            return uri
    return None


def start_auth_flow(open_browser: bool = True, timeout_sec: int = 180, callback_url: str | None = None) -> dict:
    """Start PKCE OAuth authorization using Flask callback (if matching :5055) or loopback server."""
    cfg = load_oauth_client_config()
    if not cfg["client_id"]:
        raise RuntimeError("Falta YOUTUBE_OAUTH_CLIENT_ID en .env o en work/youtube_client_secret.json.")
    if not cfg["client_secret"]:
        raise RuntimeError(
            cfg["secret_issue"]
            or "Falta el Client Secret real (GOCSPX-...) o el JSON de Google Cloud. Google lo exige para canjear el código OAuth."
        )

    verifier, challenge = _pkce_pair()
    state = secrets.token_urlsafe(20)

    preferred_uri = cfg.get("redirect_uri_override") or (_choose_web_redirect_uri(cfg) if cfg["client_type"] == "web" else None)
    use_external_server = False
    server = None

    if preferred_uri:
        parsed_w = urllib.parse.urlparse(preferred_uri)
        bind_port = int(parsed_w.port or 80)
        if callback_url and bind_port == 5055 and parsed_w.hostname == "127.0.0.1":
            redirect_uri = preferred_uri
            use_external_server = True
        else:
            bind_host = parsed_w.hostname or "127.0.0.1"
            try:
                server = http.server.HTTPServer((bind_host, bind_port), lambda *a, **kw: None)
            except OSError as exc:
                raise RuntimeError(
                    f"No se pudo abrir el puerto {bind_port} para la URI '{preferred_uri}': {exc}. "
                    f"Recomendado: usá {DEFAULT_DASHBOARD_CALLBACK_URL} y registrala en Google Cloud Console."
                ) from exc
            redirect_uri = preferred_uri
    elif callback_url:
        redirect_uri = callback_url
        use_external_server = True
    else:
        server = http.server.HTTPServer(("127.0.0.1", 0), lambda *a, **kw: None)
        redirect_uri = f"http://127.0.0.1:{server.server_address[1]}/callback"

    params = urllib.parse.urlencode(
        {
            "client_id": cfg["client_id"],
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(SCOPES),
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "access_type": "offline",
            "prompt": "consent",
        }
    )
    auth_url = f"{GOOGLE_AUTH_URL}?{params}"

    with _FLOW_LOCK:
        _ACTIVE_SESSION.clear()
        _ACTIVE_SESSION.update({
            "state": state,
            "verifier": verifier,
            "redirect_uri": redirect_uri,
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "created_at": time.time(),
        })
        _FLOW_STATE.update({
            "in_progress": True,
            "error": "",
            "auth_url": auth_url,
            "updated_at": datetime.now().strftime("%H:%M:%S"),
        })

    if not use_external_server and server is not None:
        result_box = {"done": False}

        class _CallbackHandler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return

            def do_GET(self):
                parsed = urllib.parse.urlparse(self.path)
                qs = urllib.parse.parse_qs(parsed.query)
                ok_cb, body = complete_oauth_callback(
                    code=(qs.get("code") or [""])[0],
                    state=(qs.get("state") or [""])[0],
                    error=(qs.get("error") or [""])[0],
                )
                self.send_response(200 if ok_cb else 400)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(body.encode("utf-8"))
                result_box["done"] = True

        server.RequestHandlerClass = _CallbackHandler

        def _serve_once():
            deadline = time.time() + max(5, int(timeout_sec))
            server.timeout = 1.0
            try:
                while not result_box["done"] and time.time() < deadline:
                    server.handle_request()
            finally:
                server.server_close()
                if not result_box["done"]:
                    with _FLOW_LOCK:
                        _FLOW_STATE["in_progress"] = False
                        _FLOW_STATE["error"] = "Tiempo de autorización OAuth agotado."
                        _ACTIVE_SESSION.clear()

        threading.Thread(target=_serve_once, daemon=True).start()

    if open_browser:
        try:
            webbrowser.open(auth_url)
        except Exception:
            pass
    return {"ok": True, "auth_url": auth_url, "redirect_uri": redirect_uri}


def get_valid_access_token(*, persist_refresh: bool = True) -> str:
    """Return an active Bearer token, transparently refreshing if expired."""
    tok = _read_json(TOKEN_JSON_PATH, {}) or {}
    if not isinstance(tok, dict) or not (tok.get("access_token") or tok.get("refresh_token")):
        raise RuntimeError("No hay sesión OAuth de YouTube conectada.")

    if tok.get("access_token") and float(tok.get("expires_at", 0)) > time.time() + 60:
        return str(tok["access_token"])

    refresh = str(tok.get("refresh_token") or "").strip()
    if not refresh:
        raise RuntimeError("El token expiró y no tiene refresh_token. Volvé a conectar OAuth.")

    cfg = load_oauth_client_config()
    if not cfg["client_id"] or not cfg["client_secret"]:
        raise RuntimeError("Faltan client_id/client_secret para renovar el token OAuth.")

    resp = requests.post(
        GOOGLE_TOKEN_URL,
        data={
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "refresh_token": refresh,
            "grant_type": "refresh_token",
        },
        timeout=15,
    )
    data = resp.json()
    if not resp.ok or not data.get("access_token"):
        raise RuntimeError(f"No se pudo renovar el token OAuth: {data.get('error_description') or data.get('error') or resp.status_code}")

    tok["access_token"] = data["access_token"]
    if data.get("refresh_token"):
        tok["refresh_token"] = data["refresh_token"]
    tok["expires_at"] = time.time() + float(data.get("expires_in", 3600))
    tok["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if persist_refresh:
        media_tools.atomic_write_json(TOKEN_JSON_PATH, tok, indent=2)
    return str(tok["access_token"])


def f13_read_identity(service):
    """Use the existing grant without writing tokens or requesting new OAuth scopes."""
    from f13_youtube_reporting import ReportingError, check_response

    token_doc = _read_json(TOKEN_JSON_PATH, {}) or {}
    required = {
        "reporting": "https://www.googleapis.com/auth/yt-analytics.readonly",
        "packaging": "https://www.googleapis.com/auth/youtube.readonly",
    }[service]
    if required not in str(token_doc.get("scope") or "").split():
        raise ReportingError("oauth_read_scope_missing", 24)
    token = get_valid_access_token(persist_refresh=False)
    response = requests.get(YT_CHANNELS_URL, params={"part": "id", "mine": "true", "fields": "items(id)"},
                            headers={"Authorization": f"Bearer {token}"}, timeout=10, allow_redirects=False)
    check_response(response)
    ids = {item["id"] for item in response.json().get("items", [])}
    expected = token_doc.get("channel_id")
    if len(ids) != 1 or (expected and expected not in ids):
        raise ReportingError("oauth_channel_identity_unverified", 24)
    return token, next(iter(ids))


def disconnect() -> None:
    for p in (TOKEN_JSON_PATH, CHANNEL_PROFILE_PATH):
        if os.path.isfile(p):
            os.remove(p)
    with _FLOW_LOCK:
        _FLOW_STATE.update({"in_progress": False, "error": "", "auth_url": "", "updated_at": datetime.now().strftime("%H:%M:%S")})
        _ACTIVE_SESSION.clear()


def verify_live_connection() -> dict:
    """Verify stored token works live (auto-refreshing if needed) and update cached channel metadata."""
    token = get_valid_access_token()
    ch = _fetch_basic_channel(token)
    if not ch.get("channel_id"):
        raise RuntimeError("La cuenta autorizada no tiene un canal de YouTube activo.")
    tok = _read_json(TOKEN_JSON_PATH, {}) or {}
    if isinstance(tok, dict):
        tok["channel_id"] = ch["channel_id"]
        tok["channel_title"] = ch.get("channel_title", tok.get("channel_title", ""))
        tok["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        media_tools.atomic_write_json(TOKEN_JSON_PATH, tok, indent=2)
    return {"ok": True, "channel": ch, "status": get_oauth_status()}


def fetch_channel_analytics(days: int = 28) -> dict:
    """Read basic channel info and 28-day YouTube Analytics totals."""
    token = get_valid_access_token()
    channel = _fetch_basic_channel(token)
    if not channel.get("channel_id"):
        raise RuntimeError("La cuenta autorizada no tiene un canal de YouTube activo.")

    end_d = date.today().isoformat()
    start_d = (date.today() - timedelta(days=max(1, int(days)))).isoformat()
    metrics = {}
    analytics_note = ""
    try:
        r = requests.get(
            YT_ANALYTICS_URL,
            params={
                "ids": "channel==MINE",
                "startDate": start_d,
                "endDate": end_d,
                "metrics": "views,estimatedMinutesWatched,averageViewDuration,subscribersGained",
            },
            headers={"Authorization": f"Bearer {token}"},
            timeout=12,
        )
        if r.ok:
            rows = r.json().get("rows") or []
            if rows:
                row = rows[0]
                metrics = {
                    "views_28d": int(row[0] or 0),
                    "watch_minutes_28d": int(row[1] or 0),
                    "avg_view_sec_28d": round(float(row[2] or 0), 1),
                    "subs_gained_28d": int(row[3] or 0),
                }
        else:
            analytics_note = f"Analytics HTTP {r.status_code} (verificá YouTube Analytics API habilitada en Cloud Console)"
    except Exception as exc:
        analytics_note = str(exc)

    return {"ok": True, "channel": channel, "analytics": metrics, "note": analytics_note}


def _build_channel_niche_dna(title: str, ch_desc: str, top_videos: list[dict], ranked_tags: list[str]) -> dict:
    """Synthesize deep niche identity and multi-word search angles from channel uploads."""
    fallback_angles = [
        "neurociencia procrastinación y dopamina explicación",
        "por qué tu cerebro evita empezar hábitos psicología",
        "cómo construir disciplina sin motivación hábitos atómicos",
        "corteza prefrontal autocontrol y enfoque profundo",
        "detox de dopamina qué dice la neurociencia real",
        "cómo romper el ciclo de gratificación instantánea cerebro",
        "estoicismo práctico para controlar la mente y hábitos",
        "por qué abandonamos nuestros hábitos psicología conductual",
        "reprogramar el sistema de recompensa dopamina hábitos",
        "cómo vencer la pereza y fricción mental ciencia",
        "psicología del estancamiento personal cómo reiniciar tu vida",
        "cómo entrenar la concentración y atención en el cerebro",
    ]
    fallback_dna = {
        "niche_summary": f"{title or 'Reinicia'}: neurociencia aplicada, procrastinación, dopamina, hábitos atómicos, estoicismo práctico y disciplina emocional.",
        "search_angles": fallback_angles,
        "must_match_topics": list(dict.fromkeys([
            "cerebro", "neurociencia", "dopamina", "procrastinar", "procrastinación",
            "hábitos", "habitos", "psicología", "psicologia", "disciplina", "enfoque",
            "atención", "estoicismo", "autocontrol", "mentalidad", "voluntad",
            "corteza prefrontal", "ansiedad", "productividad", "fricción",
            *[t for t in ranked_tags[:6] if len(t) >= 4],
        ])),
        "exclude_domains": [
            "masterchef", "telefe", "cocina", "receta", "reality", "farándula",
            "bukele", "política", "noticias", "noticiero", "prédica", "pastor",
            "iglesia", "dios te", "reggaeton", "videoclip", "gameplay", "fútbol",
            "camionero", "joyería", "compras", "vlog",
        ],
    }

    try:
        from google import genai
        from google.genai import types

        env = _read_env()
        gk = str(os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY") or "").strip()
        if not gk:
            return fallback_dna
        client = genai.Client(api_key=gk, http_options=types.HttpOptions(timeout=20_000))
        sample_vids = [
            {"title": v.get("title", ""), "views": v.get("views", 0), "desc": str(v.get("description") or "")[:120]}
            for v in top_videos[:15]
        ]
        prompt = (
            "Analizá en profundidad este canal de YouTube a partir de su descripción y videos reales:\n"
            f"CANAL: {title}\nDESCRIPCIÓN: {ch_desc[:400]}\nTAGS: {ranked_tags[:12]}\n"
            f"VIDEOS REALES: {json.dumps(sample_vids, ensure_ascii=False)}\n\n"
            "Generá su ADN de nicho y 14 búsquedas específicas EN ESPAÑOL (de 4 a 7 palabras cada una) para encontrar "
            "videos largos virales de canales competidores/referentes del MISMO nicho (psicología, neurociencia, "
            "disciplina, hábitos, dopamina, mentalidad) — JAMÁS palabras sueltas genéricas ni TV/noticias/religión/cocina.\n"
            'Devolvé SOLO JSON válido: {"niche_summary":"","search_angles":["..."],"must_match_topics":["..."],"exclude_domains":["..."]}'
        )
        resp = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
        )
        parsed = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", (resp.text or "").strip()))
        if isinstance(parsed, dict) and parsed.get("niche_summary") and isinstance(parsed.get("search_angles"), list):
            angles = [str(a).strip() for a in parsed["search_angles"] if len(str(a).strip().split()) >= 3]
            if len(angles) >= 6:
                return {
                    "niche_summary": str(parsed["niche_summary"])[:360],
                    "search_angles": angles[:18],
                    "must_match_topics": [str(x).lower().strip() for x in (parsed.get("must_match_topics") or fallback_dna["must_match_topics"]) if str(x).strip()][:30],
                    "exclude_domains": list(dict.fromkeys([*fallback_dna["exclude_domains"], *[str(x).lower().strip() for x in (parsed.get("exclude_domains") or []) if str(x).strip()]]))[:35],
                }
    except Exception:
        pass
    return fallback_dna


def get_channel_niche_profile(force_refresh: bool = False, max_age_sec: int = 3600) -> dict:
    """Inspect connected YouTube channel uploads, descriptions & tags to build deep niche DNA."""
    if not force_refresh and os.path.isfile(CHANNEL_PROFILE_PATH):
        age = time.time() - os.path.getmtime(CHANNEL_PROFILE_PATH)
        cached = _read_json(CHANNEL_PROFILE_PATH, {})
        if 0 <= age < max_age_sec and isinstance(cached, dict) and cached.get("channel_id") and cached.get("niche_dna"):
            return cached

    tok = _read_json(TOKEN_JSON_PATH, {}) or {}
    if not (tok.get("refresh_token") or tok.get("access_token")):
        return {}

    token = get_valid_access_token()
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.get(
        YT_CHANNELS_URL,
        params={"part": "snippet,contentDetails,topicDetails,statistics", "mine": "true"},
        headers=headers,
        timeout=10,
    )
    r.raise_for_status()
    items = r.json().get("items") or []
    if not items:
        return {}
    ch = items[0]
    snip = ch.get("snippet") or {}
    stats = ch.get("statistics") or {}
    uploads_id = (ch.get("contentDetails") or {}).get("relatedPlaylists", {}).get("uploads")

    top_videos: list[dict] = []
    tag_weights: dict[str, int] = {}
    if uploads_id:
        rp = requests.get(
            YT_PLAYLIST_ITEMS_URL,
            params={"part": "contentDetails", "playlistId": uploads_id, "maxResults": 30},
            headers=headers,
            timeout=10,
        )
        if rp.ok:
            vids = [
                it["contentDetails"]["videoId"]
                for it in (rp.json().get("items") or [])
                if (it.get("contentDetails") or {}).get("videoId")
            ]
            if vids:
                rv = requests.get(
                    YT_VIDEOS_URL,
                    params={"part": "snippet,statistics,contentDetails", "id": ",".join(vids)},
                    headers=headers,
                    timeout=10,
                )
                if rv.ok:
                    for v in rv.json().get("items") or []:
                        v_sn = v.get("snippet") or {}
                        v_st = v.get("statistics") or {}
                        views = int(v_st.get("viewCount", 0) or 0)
                        top_videos.append({
                            "video_id": v.get("id", ""),
                            "title": str(v_sn.get("title") or ""),
                            "description": str(v_sn.get("description") or "")[:200],
                            "views": views,
                            "duration": str((v.get("contentDetails") or {}).get("duration") or ""),
                        })
                        for raw_tag in v_sn.get("tags") or []:
                            for part in str(raw_tag).split(","):
                                t = re.sub(r"\s+", " ", part).strip().lower()
                                if 3 <= len(t) <= 45 and not t.startswith("#"):
                                    tag_weights[t] = tag_weights.get(t, 0) + max(10, views)

    top_videos.sort(key=lambda x: x.get("views", 0), reverse=True)
    ranked_tags = [k for k, _ in sorted(tag_weights.items(), key=lambda kv: kv[1], reverse=True)[:15]]

    analytics_28d = {}
    try:
        an = fetch_channel_analytics(days=28)
        analytics_28d = an.get("analytics") or {}
    except Exception:
        pass

    ch_title = str(snip.get("title") or "")
    ch_desc = str(snip.get("description") or "")[:500]
    niche_dna = _build_channel_niche_dna(ch_title, ch_desc, top_videos, ranked_tags)

    profile = {
        "channel_id": str(ch.get("id") or ""),
        "channel_title": ch_title,
        "description": ch_desc,
        "subscribers": int(stats.get("subscriberCount", 0) or 0),
        "views_total": int(stats.get("viewCount", 0) or 0),
        "videos_total": int(stats.get("videoCount", 0) or 0),
        "analytics_28d": analytics_28d,
        "top_tags": ranked_tags,
        "top_videos": top_videos[:6],
        "niche_dna": niche_dna,
        "suggested_queries": niche_dna.get("search_angles") or ranked_tags[:6],
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    os.makedirs(WORK_DIR, exist_ok=True)
    media_tools.atomic_write_json(CHANNEL_PROFILE_PATH, profile, indent=2)
    return profile


def _parse_iso_duration(raw: str) -> tuple[int, str]:
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", str(raw or "").strip())
    if not m:
        return 0, ""
    h = int(m.group(1) or 0)
    mi = int(m.group(2) or 0)
    s = int(m.group(3) or 0)
    total = h * 3600 + mi * 60 + s
    if h > 0:
        return total, f"{h}:{mi:02d}:{s:02d}"
    return total, f"{mi}:{s:02d}"


def _safe_analytics_query(headers: dict, params: dict) -> tuple[list[dict], list[list], str]:
    try:
        r = requests.get(YT_ANALYTICS_URL, params=params, headers=headers, timeout=12)
        if not r.ok:
            return [], [], f"HTTP {r.status_code}: {r.text[:140]}"
        data = r.json() or {}
        return data.get("columnHeaders") or [], data.get("rows") or [], ""
    except Exception as exc:
        return [], [], str(exc)


def fetch_full_channel_studio(days: int = 28, force_refresh: bool = False) -> dict:
    """Fetch pure channel showcase (avatar, banner, videos) + Studio Analytics + traffic sources."""
    days_ok = max(7, min(90, int(days or 28)))
    cache_path = os.path.join(WORK_DIR, f"channel_studio_{days_ok}d.json")
    if not force_refresh and os.path.isfile(cache_path):
        age = time.time() - os.path.getmtime(cache_path)
        cached = _read_json(cache_path, {})
        if 0 <= age < 300 and isinstance(cached, dict) and cached.get("ok") and cached.get("channel"):
            return {**cached, "cached": True}

    token = get_valid_access_token()
    headers = {"Authorization": f"Bearer {token}"}

    r_ch = requests.get(
        YT_CHANNELS_URL,
        params={"part": "snippet,statistics,brandingSettings,contentDetails", "mine": "true"},
        headers=headers,
        timeout=12,
    )
    r_ch.raise_for_status()
    items = r_ch.json().get("items") or []
    if not items:
        raise RuntimeError("La cuenta OAuth conectada no tiene un canal de YouTube activo.")
    ch = items[0]
    snip = ch.get("snippet") or {}
    stats = ch.get("statistics") or {}
    branding = (ch.get("brandingSettings") or {}).get("image") or {}
    thumbs = snip.get("thumbnails") or {}
    avatar_url = str((thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url") or "")
    banner_url = str(branding.get("bannerExternalUrl") or "")
    uploads_id = (ch.get("contentDetails") or {}).get("relatedPlaylists", {}).get("uploads")
    custom_url = str(snip.get("customUrl") or "")

    channel_info = {
        "channel_id": str(ch.get("id") or ""),
        "title": str(snip.get("title") or "Reinicia"),
        "custom_url": custom_url,
        "handle": custom_url if custom_url.startswith("@") else (f"@{custom_url}" if custom_url else "@ReiniciaHoy"),
        "description": str(snip.get("description") or ""),
        "country": str(snip.get("country") or ""),
        "published_at": str(snip.get("publishedAt") or "")[:10],
        "avatar_url": avatar_url,
        "banner_url": banner_url,
        "subscribers": int(stats.get("subscriberCount", 0) or 0),
        "views_total": int(stats.get("viewCount", 0) or 0),
        "videos_total": int(stats.get("videoCount", 0) or 0),
        "channel_url": f"https://www.youtube.com/{custom_url}" if custom_url else f"https://www.youtube.com/channel/{ch.get('id', '')}",
    }

    end_d = date.today().isoformat()
    start_d = (date.today() - timedelta(days=days_ok)).isoformat()

    def _fetch_uploads():
        if not uploads_id:
            return []
        rp = requests.get(
            YT_PLAYLIST_ITEMS_URL,
            params={"part": "contentDetails", "playlistId": uploads_id, "maxResults": 50},
            headers=headers,
            timeout=12,
        )
        if not rp.ok:
            return []
        vid_ids = [
            it["contentDetails"]["videoId"]
            for it in (rp.json().get("items") or [])
            if (it.get("contentDetails") or {}).get("videoId")
        ]
        if not vid_ids:
            return []
        rv = requests.get(
            YT_VIDEOS_URL,
            params={"part": "snippet,statistics,contentDetails,status", "id": ",".join(vid_ids[:50])},
            headers=headers,
            timeout=12,
        )
        if not rv.ok:
            return []
        now_utc = datetime.now(timezone.utc)
        rows = []
        for v in rv.json().get("items") or []:
            sn = v.get("snippet") or {}
            vst = v.get("statistics") or {}
            cd = v.get("contentDetails") or {}
            status_obj = v.get("status") or {}
            t_map = sn.get("thumbnails") or {}
            thumb = str((t_map.get("maxres") or t_map.get("high") or t_map.get("medium") or {}).get("url") or "")
            dur_sec, dur_str = _parse_iso_duration(cd.get("duration", ""))
            pub_raw = str(sn.get("publishedAt") or "")
            hours_old = 24.0
            days_ago = 1
            if pub_raw:
                try:
                    dt_pub = datetime.fromisoformat(pub_raw.replace("Z", "+00:00"))
                    delta_h = max(1.0, (now_utc - dt_pub).total_seconds() / 3600.0)
                    hours_old = delta_h
                    days_ago = max(0, int(delta_h // 24))
                except ValueError:
                    pass
            views = int(vst.get("viewCount", 0) or 0)
            likes = int(vst.get("likeCount", 0) or 0)
            comments = int(vst.get("commentCount", 0) or 0)
            rows.append({
                "video_id": str(v.get("id") or ""),
                "url": f"https://www.youtube.com/watch?v={v.get('id', '')}",
                "title": str(sn.get("title") or ""),
                "description": str(sn.get("description") or "")[:300],
                "published_at": pub_raw[:10],
                "public_published_at": pub_raw if status_obj.get("privacyStatus") == "public" else None,
                "days_ago": days_ago,
                "thumbnail": thumb,
                "duration_sec": dur_sec,
                "duration_str": dur_str,
                "is_short": 0 < dur_sec <= 65,
                "views": views,
                "likes": likes,
                "comments": comments,
                "vph": round(views / hours_old, 2),
                "engagement_pct": round(((likes + comments) / max(1, views)) * 100.0, 2),
                "privacy": str(status_obj.get("privacyStatus") or "public"),
                "tags": (sn.get("tags") or [])[:12],
            })
        return rows

    def _fetch_totals():
        cols, rows, err = _safe_analytics_query(headers, {
            "ids": "channel==MINE",
            "startDate": start_d,
            "endDate": end_d,
            "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost,likes,comments,shares",
        })
        if err or not rows:
            cols, rows, err2 = _safe_analytics_query(headers, {
                "ids": "channel==MINE",
                "startDate": start_d,
                "endDate": end_d,
                "metrics": "views,estimatedMinutesWatched,averageViewDuration,subscribersGained",
            })
            err = err2 if err2 else err
        if not rows:
            return {}, err
        col_names = [str(c.get("name") or "") for c in cols]
        r0 = rows[0]
        mapped = {col_names[i]: r0[i] for i in range(min(len(col_names), len(r0)))}
        gained = int(mapped.get("subscribersGained", 0) or 0)
        lost = int(mapped.get("subscribersLost", 0) or 0)
        mins = float(mapped.get("estimatedMinutesWatched", 0) or 0)
        avg_sec = float(mapped.get("averageViewDuration", 0) or 0)
        return {
            "views": int(mapped.get("views", 0) or 0),
            "watch_minutes": int(round(mins)),
            "watch_hours": round(mins / 60.0, 1),
            "avg_view_sec": round(avg_sec, 1),
            "avg_view_str": f"{int(avg_sec // 60)}:{int(avg_sec % 60):02d}",
            "retention_pct": round(float(mapped.get("averageViewPercentage", 0) or 0), 1),
            "subs_gained": gained,
            "subs_lost": lost,
            "subs_net": gained - lost,
            "likes": int(mapped.get("likes", 0) or 0),
            "comments": int(mapped.get("comments", 0) or 0),
            "shares": int(mapped.get("shares", 0) or 0),
        }, ""

    def _fetch_daily():
        cols, rows, _ = _safe_analytics_query(headers, {
            "ids": "channel==MINE",
            "startDate": start_d,
            "endDate": end_d,
            "dimensions": "day",
            "metrics": "views,estimatedMinutesWatched,subscribersGained",
            "sort": "day",
        })
        return [
            {
                "day": str(r[0]),
                "views": int(r[1] or 0),
                "watch_minutes": int(round(float(r[2] or 0))),
                "subs_gained": int(r[3] or 0) if len(r) > 3 else 0,
            }
            for r in rows
        ]

    def _fetch_per_video():
        cols, rows, err = _safe_analytics_query(headers, {
            "ids": "channel==MINE",
            "startDate": start_d,
            "endDate": end_d,
            "dimensions": "video",
            "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
            "maxResults": 30,
            "sort": "-views",
        })
        if err or not rows:
            cols, rows, _ = _safe_analytics_query(headers, {
                "ids": "channel==MINE",
                "startDate": start_d,
                "endDate": end_d,
                "dimensions": "video",
                "metrics": "views,estimatedMinutesWatched,averageViewDuration,subscribersGained",
                "maxResults": 30,
                "sort": "-views",
            })
        col_names = [str(c.get("name") or "") for c in cols]
        out = {}
        for row in rows:
            vid = str(row[0] or "")
            m = {col_names[i]: row[i] for i in range(min(len(col_names), len(row)))}
            out[vid] = {
                "period_views": int(m.get("views", 0) or 0),
                "period_watch_minutes": int(round(float(m.get("estimatedMinutesWatched", 0) or 0))),
                "period_avg_sec": round(float(m.get("averageViewDuration", 0) or 0), 1),
                "period_retention_pct": round(float(m.get("averageViewPercentage", 0) or 0), 1),
                "period_subs_gained": int(m.get("subscribersGained", 0) or 0),
            }
        return out

    def _fetch_traffic():
        _, rows, _ = _safe_analytics_query(headers, {
            "ids": "channel==MINE",
            "startDate": start_d,
            "endDate": end_d,
            "dimensions": "insightTrafficSourceType",
            "metrics": "views,estimatedMinutesWatched",
            "maxResults": 10,
            "sort": "-views",
        })
        labels = {
            "EXT_URL": "Externo",
            "YT_SEARCH": "Búsqueda YouTube",
            "BROWSE_FEATURES": "Explorar / Inicio YT",
            "SUGGESTED": "Videos Sugeridos",
            "RELATED_VIDEO": "Videos Sugeridos",
            "SHORTS": "Feed de Shorts",
            "NO_LINK_OTHER": "Directo / Otros",
            "SUBSCRIBER": "Suscriptores",
            "NOTIFICATION": "Notificaciones",
            "CHANNEL": "Página del Canal",
            "YT_CHANNEL": "Página del Canal",
            "YT_OTHER_PAGE": "Otras páginas de YouTube",
            "SOUND_PAGE": "Página de Audio / Shorts",
            "PLAYLIST": "Playlists",
            "END_SCREEN": "Pantallas Finales",
        }
        total_v = sum(int(r[1] or 0) for r in rows) or 1
        return [
            {
                "source": str(r[0]),
                "label": labels.get(str(r[0]), str(r[0]).replace("_", " ").title()),
                "views": int(r[1] or 0),
                "watch_minutes": int(round(float(r[2] or 0))),
                "pct": round((int(r[1] or 0) / total_v) * 100.0, 1),
            }
            for r in rows
        ]

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        f_uploads = ex.submit(_fetch_uploads)
        f_totals = ex.submit(_fetch_totals)
        f_daily = ex.submit(_fetch_daily)
        f_pervid = ex.submit(_fetch_per_video)
        f_traffic = ex.submit(_fetch_traffic)
        videos = f_uploads.result()
        totals, analytics_note = f_totals.result()
        daily_series = f_daily.result()
        per_vid = f_pervid.result()
        traffic_sources = f_traffic.result()

    for v in videos:
        pv = per_vid.get(v["video_id"]) or {}
        v.update(pv)
        if "period_retention_pct" not in v:
            v["period_retention_pct"] = round((float(pv.get("period_avg_sec") or 0) / max(1, v["duration_sec"])) * 100.0, 1) if v["duration_sec"] and pv.get("period_avg_sec") else 0.0

    # Compute aggregate insights
    long_vids = [v for v in videos if not v["is_short"] and v["privacy"] == "public"]
    short_vids = [v for v in videos if v["is_short"] and v["privacy"] == "public"]
    avg_views_long = round(sum(v["views"] for v in long_vids) / max(1, len(long_vids)), 1) if long_vids else 0
    avg_views_all = round(sum(v["views"] for v in videos) / max(1, len(videos)), 1) if videos else 0

    result = {
        "ok": True,
        "days": days_ok,
        "start_date": start_d,
        "end_date": end_d,
        "channel": channel_info,
        "analytics": totals,
        "analytics_note": analytics_note,
        "daily_series": daily_series,
        "traffic_sources": traffic_sources,
        "videos": videos,
        "summary": {
            "long_count": len(long_vids),
            "short_count": len(short_vids),
            "avg_views_long": avg_views_long,
            "avg_views_all": avg_views_all,
            "best_video": max(videos, key=lambda x: x["views"]) if videos else None,
        },
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "cached": False,
    }
    os.makedirs(WORK_DIR, exist_ok=True)
    media_tools.atomic_write_json(cache_path, result, indent=2)
    return result


def upload_private_draft(
    carpeta_video: str,
    title: str | None = None,
    description: str | None = None,
    tags: list[str] | None = None,
    privacy: str = "private",
    progress_cb=None,
) -> dict:
    """Upload ``video_final_1080p.mp4`` strictly as a private/unlisted YouTube Studio draft."""
    privacy_ok = str(privacy or "private").strip().lower()
    if privacy_ok not in ("private", "unlisted"):
        raise ValueError("Por seguridad, solo se permite subir como 'private' o 'unlisted' (nunca 'public').")

    mp4_path = os.path.join(carpeta_video, "video_final_1080p.mp4")
    if not os.path.isfile(mp4_path) or os.path.getsize(mp4_path) < 100 * 1024:
        raise RuntimeError("El proyecto todavía no tiene video_final_1080p.mp4 válido.")

    proy = _read_json(os.path.join(carpeta_video, "proyecto.json"), {}) or {}
    emp_file = _read_json(os.path.join(carpeta_video, "empaque_seo.json"), {}) or {}
    emp = proy.get("empaque") if isinstance(proy.get("empaque"), dict) and proy.get("empaque") else emp_file
    if not isinstance(emp, dict):
        emp = {}

    final_title = str(
        title or emp.get("titulo_ganador") or proy.get("idea", {}).get("tema") or os.path.basename(carpeta_video)
    ).strip()[:100]
    desc_parts = [str(emp.get("descripcion_seo") or "").strip()]
    if emp.get("timestamps_reales"):
        desc_parts.append(str(emp["timestamps_reales"]).strip())
    final_desc = str(description or "\n\n".join(p for p in desc_parts if p)).strip()[:4900]
    raw_tags = tags if tags is not None else emp.get("tags_youtube_sugeridas") or ["Reinicia", "disciplina", "hábitos"]
    final_tags = [str(t).strip()[:40] for t in raw_tags if str(t).strip()][:20]

    token = get_valid_access_token()
    file_size = os.path.getsize(mp4_path)
    meta = {
        "snippet": {
            "title": final_title,
            "description": final_desc,
            "tags": final_tags,
            "categoryId": "27",  # Education
            "defaultLanguage": "es",
        },
        "status": {
            "privacyStatus": privacy_ok,
            "selfDeclaredMadeForKids": False,
        },
    }
    init_resp = requests.post(
        YT_UPLOAD_INIT_URL,
        params={"uploadType": "resumable", "part": "snippet,status"},
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(file_size),
            "X-Upload-Content-Type": "video/mp4",
        },
        json=meta,
        timeout=20,
    )
    if not init_resp.ok:
        raise RuntimeError(f"No pude iniciar la subida a YouTube ({init_resp.status_code}): {init_resp.text[:260]}")
    upload_url = init_resp.headers.get("Location")
    if not upload_url:
        raise RuntimeError("YouTube no devolvió URL de sesión resumable.")

    chunk_size = 8 * 1024 * 1024
    sent = 0
    video_data = None
    with open(mp4_path, "rb") as fh:
        while sent < file_size:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            end = sent + len(chunk) - 1
            headers = {
                "Content-Length": str(len(chunk)),
                "Content-Range": f"bytes {sent}-{end}/{file_size}",
                "Content-Type": "video/mp4",
            }
            put_resp = requests.put(upload_url, headers=headers, data=chunk, timeout=180)
            sent = end + 1
            if callable(progress_cb):
                progress_cb(round((sent / float(file_size)) * 100.0, 1))
            if put_resp.status_code in (200, 201):
                video_data = put_resp.json()
                break
            if put_resp.status_code != 308:
                raise RuntimeError(f"Error subiendo chunk ({put_resp.status_code}): {put_resp.text[:260]}")

    if not isinstance(video_data, dict) or not video_data.get("id"):
        raise RuntimeError("La subida terminó sin recibir video ID de YouTube.")

    vid = str(video_data["id"])
    draft_info = {
        "video_id": vid,
        "studio_url": f"https://studio.youtube.com/video/{vid}/edit",
        "watch_url": f"https://youtu.be/{vid}",
        "privacyStatus": privacy_ok,
        "title": final_title,
        "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    if os.path.isfile(os.path.join(carpeta_video, "proyecto.json")):
        proy["youtube_draft"] = draft_info
        media_tools.atomic_write_json(os.path.join(carpeta_video, "proyecto.json"), proy, indent=2)
    try:
        import memoria_studio
        memoria_studio.record_video_event(carpeta_video, event="subido_yt", extra={"youtube_draft": draft_info})
    except Exception:
        pass
    return {"ok": True, **draft_info}


def _cli() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="YouTube OAuth standalone CLI (sin dashboard)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--status", action="store_true", help="Mostrar estado OAuth actual (sin secretos)")
    group.add_argument("--auth", action="store_true", help="Iniciar reautorización OAuth PKCE vía servidor loopback local")
    parser.add_argument("--no-browser", action="store_true", help="No abrir el navegador automáticamente")
    parser.add_argument("--timeout", type=int, default=180, help="Tiempo máximo de espera del callback (segundos)")
    args = parser.parse_args()
    if args.status:
        print(json.dumps(get_oauth_status(), indent=2, ensure_ascii=False))
        return 0
    res = start_auth_flow(open_browser=not args.no_browser, timeout_sec=args.timeout, callback_url=None)
    print(json.dumps({"ok": True, "auth_url": res.get("auth_url"), "redirect_uri": res.get("redirect_uri")}, indent=2, ensure_ascii=False))
    deadline = time.time() + max(10, int(args.timeout))
    while time.time() < deadline:
        st = get_oauth_status()
        if not (st.get("flow") or {}).get("in_progress"):
            print(json.dumps(st, indent=2, ensure_ascii=False))
            return 0 if st.get("connected") else 1
        time.sleep(0.5)
    print(json.dumps({"ok": False, "error": "Timeout esperando callback OAuth."}, indent=2, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    raise SystemExit(_cli())
