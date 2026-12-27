"""Centralized local security utilities for Reinicia Studio.

Provides:
- Shared local per-user authentication token (`work/.studio_local_token`) for
  inter-service and Dashboard SPA anti-CSRF protection.
- Strict Host header validation (anti-DNS-Rebinding).
- Strict Origin / CORS allowlist validation (no wildcard `*`).
- Safe subpath containment & reserved-directory protection.
- Safe HTTP(S) URL scheme validation (blocks `javascript:` / `data:` injection).
- CLI argument sanitization & secret redaction for logs/errors.
"""

from __future__ import annotations

import hmac
import ipaddress
import os
import re
import secrets
import socket
import stat
import subprocess
import threading
import urllib.parse
import urllib.request

D = os.path.dirname(os.path.abspath(__file__))
TOKEN_FILE = os.path.join(D, "work", ".studio_local_token")
_TOKEN_LOCK = threading.Lock()
_CACHED_TOKEN: str = ""

_LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "[::1]"})

_SECRET_PATTERNS = (
    (re.compile(r"AIza[0-9A-Za-z_\-]{20,}"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"GOCSPX-[0-9A-Za-z_\-]{12,}"), "[REDACTED_OAUTH_SECRET]"),
    (re.compile(r"ya29\.[0-9A-Za-z._\-]{20,}"), "[REDACTED_OAUTH_TOKEN]"),
    (re.compile(r"\bsk-[0-9A-Za-z_\-]{16,}"), "[REDACTED_API_KEY]"),
    (re.compile(r"([?&](?:key|api_key|apikey|token|access_token|refresh_token)=)[^&\s\"'<>]+", re.I), r"\1[REDACTED]"),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]{12,}", re.I), r"\1[REDACTED]"),
    (re.compile(r"(X-Studio-Token[\"']?\s*[:=]\s*[\"']?)[A-Fa-f0-9]{16,}", re.I), r"\1[REDACTED_STUDIO_TOKEN]"),
)

FLOW_IMAGE_ALLOWED_EXACT_HOSTS = frozenset({
    "flow.google.com",
    "labs.google",
    "storage.googleapis.com",
})
FLOW_IMAGE_ALLOWED_HOST_SUFFIXES = (
    ".googleusercontent.com",
    ".googleapis.com",
)

_SAFE_CLI_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-]{0,63}$")


def _restrict_windows_acl(path: str) -> None:
    """Best-effort restriction of token file ACL to the current Windows user."""
    if os.name != "nt":
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        return
    user = os.environ.get("USERNAME") or ""
    if not user:
        return
    try:
        subprocess.run(
            ["icacls", path, "/inheritance:r", "/grant:r", f"{user}:(R,W)"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        pass


def get_studio_token(force_reload: bool = False) -> str:
    """Return the persistent shared local token, creating it atomically if absent."""
    global _CACHED_TOKEN
    with _TOKEN_LOCK:
        if _CACHED_TOKEN and not force_reload:
            return _CACHED_TOKEN
        env_tok = os.environ.get("REINICIA_STUDIO_TOKEN", "").strip()
        if len(env_tok) >= 32:
            _CACHED_TOKEN = env_tok
            return _CACHED_TOKEN
        if os.path.isfile(TOKEN_FILE):
            try:
                tok = open(TOKEN_FILE, encoding="utf-8").read().strip()
                if len(tok) >= 32:
                    _CACHED_TOKEN = tok
                    return _CACHED_TOKEN
            except OSError:
                pass
        os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
        tok = secrets.token_hex(32)
        tmp = f"{TOKEN_FILE}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(tok)
        os.replace(tmp, TOKEN_FILE)
        _restrict_windows_acl(TOKEN_FILE)
        _CACHED_TOKEN = tok
        return _CACHED_TOKEN


def verify_studio_token(candidate: str | None) -> bool:
    """Constant-time validation of X-Studio-Token against the shared local token."""
    if not candidate or not isinstance(candidate, str):
        return False
    expected = get_studio_token()
    if hmac.compare_digest(candidate.strip(), expected):
        return True
    # Reload once in case another service regenerated the token file
    reloaded = get_studio_token(force_reload=True)
    return hmac.compare_digest(candidate.strip(), reloaded)


def studio_auth_headers(extra: dict | None = None) -> dict[str, str]:
    """Return HTTP headers containing the shared local authentication token."""
    hdrs = {"X-Studio-Token": get_studio_token()}
    if isinstance(extra, dict):
        hdrs.update(extra)
    return hdrs


def is_valid_local_host(host_header: str | None, expected_port: int | None = None) -> bool:
    """Validate the HTTP Host header to block DNS Rebinding attacks."""
    raw = str(host_header or "").strip().lower()
    if not raw:
        return False
    host = raw
    port_str = ""
    if raw.startswith("["):
        end = raw.find("]")
        if end == -1:
            return False
        host = raw[: end + 1]
        rest = raw[end + 1 :]
        if rest.startswith(":"):
            port_str = rest[1:]
        elif rest:
            return False
    elif ":" in raw:
        host, port_str = raw.rsplit(":", 1)
    if host not in _LOCAL_HOSTS:
        return False
    if port_str:
        if not port_str.isdigit():
            return False
        if expected_port is not None and int(port_str) != int(expected_port):
            return False
    return True


def allowed_origins_for_ports(ports: tuple[int, ...] | list[int]) -> set[str]:
    origins: set[str] = set()
    for p in ports:
        origins.add(f"http://127.0.0.1:{int(p)}")
        origins.add(f"http://localhost:{int(p)}")
    return origins


def is_allowed_origin(
    origin: str | None,
    allowed_ports: tuple[int, ...] | list[int],
    allow_chrome_extension: bool = False,
) -> bool:
    """Return True if *origin* is explicitly permitted (never wildcard `*`)."""
    raw = str(origin or "").strip()
    if not raw:
        return False
    if raw in allowed_origins_for_ports(allowed_ports):
        return True
    if allow_chrome_extension and raw.startswith("chrome-extension://"):
        ext_id = raw[len("chrome-extension://") :]
        return bool(re.fullmatch(r"[a-p]{32}|[a-z0-9]{16,64}", ext_id))
    return False


def is_reparse_or_symlink(path: str) -> bool:
    """Return True if *path* is a symlink or Windows NTFS junction/reparse point."""
    if not path or not os.path.lexists(path):
        return False
    try:
        st = os.lstat(path)
    except OSError:
        return True
    if stat.S_ISLNK(st.st_mode):
        return True
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
    if getattr(st, "st_file_attributes", 0) & reparse_flag:
        return True
    return False


def is_safe_subpath(
    base_dir: str,
    target_path: str,
    must_not_equal_base: bool = True,
    reserved_top_names: set[str] | frozenset[str] | None = None,
) -> bool:
    """Ensure *target_path* resolves strictly inside *base_dir* without traversal."""
    if not base_dir or not target_path:
        return False
    try:
        base_real = os.path.realpath(base_dir)
        target_real = os.path.realpath(target_path)
        if os.path.normcase(os.path.commonpath([base_real, target_real])) != os.path.normcase(base_real):
            return False
    except ValueError:
        return False
    if must_not_equal_base and os.path.normcase(target_real) == os.path.normcase(base_real):
        return False
    if reserved_top_names:
        rel = os.path.relpath(target_real, base_real)
        top = rel.split(os.sep, 1)[0].strip().lower()
        if top in {n.lower() for n in reserved_top_names}:
            return False
    return True


def is_safe_subpath_no_reparse(
    base_dir: str,
    target_path: str,
    must_not_equal_base: bool = True,
    reserved_top_names: set[str] | frozenset[str] | None = None,
    allow_missing_leaf: bool = True,
) -> bool:
    """Strict subpath containment blocking traversal, symlinks, and Windows junctions/reparse points."""
    if not is_safe_subpath(
        base_dir,
        target_path,
        must_not_equal_base=must_not_equal_base,
        reserved_top_names=reserved_top_names,
    ):
        return False
    try:
        base_abs = os.path.abspath(base_dir)
        target_abs = os.path.abspath(target_path)
        if os.path.normcase(os.path.commonpath([base_abs, target_abs])) != os.path.normcase(base_abs):
            return False
        if must_not_equal_base and os.path.normcase(target_abs) == os.path.normcase(base_abs):
            return False
        if not allow_missing_leaf and not os.path.lexists(target_abs):
            return False
        rel = os.path.relpath(target_abs, base_abs)
        if rel in ("", "."):
            return not must_not_equal_base
        cur = base_abs
        for part in rel.split(os.sep):
            if not part or part in (".", ".."):
                return False
            cur = os.path.join(cur, part)
            if os.path.lexists(cur) and is_reparse_or_symlink(cur):
                return False
    except (OSError, ValueError):
        return False
    return True


def _is_host_allowed(
    hostname: str,
    exact_hosts: frozenset[str] = FLOW_IMAGE_ALLOWED_EXACT_HOSTS,
    host_suffixes: tuple[str, ...] = FLOW_IMAGE_ALLOWED_HOST_SUFFIXES,
) -> bool:
    h = str(hostname or "").strip().lower().rstrip(".")
    if not h:
        return False
    if h in exact_hosts:
        return True
    return any(h.endswith(suf) and len(h) > len(suf) for suf in host_suffixes)


def _is_public_global_ip(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(str(ip_str).strip())
    except ValueError:
        return False
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    return bool(
        addr.is_global
        and not addr.is_private
        and not addr.is_loopback
        and not addr.is_link_local
        and not addr.is_multicast
        and not addr.is_reserved
        and not addr.is_unspecified
    )


def validate_remote_image_url(
    url: str | None,
    *,
    exact_hosts: frozenset[str] = FLOW_IMAGE_ALLOWED_EXACT_HOSTS,
    host_suffixes: tuple[str, ...] = FLOW_IMAGE_ALLOWED_HOST_SUFFIXES,
    resolve_dns: bool = True,
    resolver=None,
) -> tuple[bool, str]:
    """Validate an external Flow image URL against SSRF (scheme, port, allowlist, and public IP DNS check)."""
    raw = str(url or "").strip()
    if not raw or len(raw) > 4096:
        return False, "URL vacía o demasiado larga."
    parsed = urllib.parse.urlsplit(raw)
    if parsed.scheme.lower() != "https":
        return False, f"Esquema no permitido ({parsed.scheme or 'vacío'}); solo se admite https://."
    if parsed.username or parsed.password:
        return False, "Credenciales embebidas en URL no permitidas."
    hostname = (parsed.hostname or "").strip().lower().rstrip(".")
    if not hostname:
        return False, "Hostname vacío."
    try:
        port = parsed.port
    except ValueError:
        return False, "Puerto inválido en URL."
    if port not in (None, 443):
        return False, f"Puerto no permitido ({port}); solo 443."
    # Block literal IPs regardless of value (must be an allowlisted domain)
    try:
        ipaddress.ip_address(hostname)
        return False, "Direcciones IP literales no están permitidas."
    except ValueError:
        pass
    if not _is_host_allowed(hostname, exact_hosts=exact_hosts, host_suffixes=host_suffixes):
        return False, f"Host fuera de la lista permitida de Google Flow: {hostname}"
    if resolve_dns:
        lookup = resolver or socket.getaddrinfo
        try:
            infos = lookup(hostname, 443, type=socket.SOCK_STREAM)
        except Exception as exc:
            return False, f"No se pudo resolver DNS para {hostname}: {exc}"
        ips = [info[4][0] for info in infos if info and len(info) >= 5 and info[4]]
        if not ips:
            return False, f"Sin direcciones IP resueltas para {hostname}."
        for ip_s in ips:
            if not _is_public_global_ip(ip_s):
                return False, f"Destino IP no público bloqueado ({ip_s}) para {hostname}."
    return True, "ok"


def fetch_validated_image_bytes(
    url: str,
    *,
    exact_hosts: frozenset[str] = FLOW_IMAGE_ALLOWED_EXACT_HOSTS,
    host_suffixes: tuple[str, ...] = FLOW_IMAGE_ALLOWED_HOST_SUFFIXES,
    max_bytes: int = 25 * 1024 * 1024,
    timeout: int = 25,
    max_redirects: int = 3,
    resolver=None,
) -> bytes:
    """Download remote image bytes only from validated HTTPS allowlisted hosts, re-validating every redirect."""
    ok, reason = validate_remote_image_url(
        url,
        exact_hosts=exact_hosts,
        host_suffixes=host_suffixes,
        resolve_dns=True,
        resolver=resolver,
    )
    if not ok:
        raise ValueError(f"SSRF_URL_BLOCKED: {reason}")

    hops = {"count": 0}

    class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            hops["count"] += 1
            if hops["count"] > max_redirects:
                raise ValueError(f"SSRF_REDIRECT_BLOCKED: demasiadas redirecciones (>{max_redirects}).")
            resolved_url = urllib.parse.urljoin(req.full_url, str(newurl or ""))
            r_ok, r_reason = validate_remote_image_url(
                resolved_url,
                exact_hosts=exact_hosts,
                host_suffixes=host_suffixes,
                resolve_dns=True,
                resolver=resolver,
            )
            if not r_ok:
                raise ValueError(f"SSRF_REDIRECT_BLOCKED: {r_reason}")
            return super().redirect_request(req, fp, code, msg, headers, resolved_url)

    opener = urllib.request.build_opener(_SafeRedirectHandler())
    req = urllib.request.Request(str(url).strip(), headers={"User-Agent": "Mozilla/5.0"})
    with opener.open(req, timeout=timeout) as resp:
        final_url = str(getattr(resp, "geturl", lambda: url)() or url)
        f_ok, f_reason = validate_remote_image_url(
            final_url,
            exact_hosts=exact_hosts,
            host_suffixes=host_suffixes,
            resolve_dns=True,
            resolver=resolver,
        )
        if not f_ok:
            raise ValueError(f"SSRF_FINAL_URL_BLOCKED: {f_reason}")
        data = resp.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise ValueError(f"Imagen remota excede el tamaño máximo permitido ({max_bytes} bytes).")
        return data


def is_safe_http_url(url: str | None) -> bool:
    """Allow only http://, https://, or relative root paths (blocks javascript:/data:)."""
    raw = str(url or "").strip()
    if not raw:
        return False
    low = raw.lower()
    if low.startswith(("http://", "https://")):
        return True
    if raw.startswith("/") and not raw.startswith("//"):
        return True
    return False


def sanitize_cli_arg(value: str | None, max_len: int = 64, default: str = "") -> str:
    """Validate safe identifier for CLI flag values (prevents flag/command injection)."""
    raw = str(value or "").strip()
    if not raw or len(raw) > max_len or raw.startswith("-"):
        return default
    if not _SAFE_CLI_RE.fullmatch(raw):
        return default
    return raw


def redact_secrets(text: str | None) -> str:
    """Scrub API keys, OAuth tokens, and secret query parameters from logs/errors."""
    s = str(text or "")
    for pat, repl in _SECRET_PATTERNS:
        s = pat.sub(repl, s)
    return s
