"""Small read-only client for vidIQ's hosted Streamable HTTP MCP service."""

import json
import re
from datetime import datetime, timedelta, timezone

import requests

SERVER_URL = "https://mcp.vidiq.com/mcp"
PROTOCOL_VERSION = "2025-03-26"


class VidIQMCPError(RuntimeError):
    pass


class VidIQMCPClient:
    def __init__(self, api_key):
        api_key = str(api_key or "").strip()
        if not api_key:
            raise VidIQMCPError("Falta la clave de vidIQ MCP.")
        self.api_key = api_key
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "User-Agent": "Reinicia-Studio/5.3 (vidIQ read-only MCP client)",
        })
        self.session_id = ""
        self.protocol_version = PROTOCOL_VERSION
        self.initialized = False
        self._request_id = 0

    def close(self):
        self.session.close()

    def _next_id(self):
        self._request_id += 1
        return self._request_id

    @staticmethod
    def _extract_messages(response):
        response.encoding = "utf-8"
        content_type = response.headers.get("Content-Type", "").lower()
        if "text/event-stream" not in content_type:
            if response.status_code == 202 or not response.content:
                return []
            try:
                payload = json.loads(response.content.decode("utf-8", errors="replace"))
            except ValueError as exc:
                raise VidIQMCPError("vidIQ MCP devolvió una respuesta que no es JSON.") from exc
            return payload if isinstance(payload, list) else [payload]

        messages = []
        data_lines = []
        try:
            for raw_line in response.iter_lines(decode_unicode=False):
                if raw_line is None:
                    continue
                line = raw_line.decode("utf-8", errors="replace") if isinstance(raw_line, bytes) else raw_line
                if line.startswith("data:"):
                    data_lines.append(line[5:].strip())
                elif not line.strip() and data_lines:
                    data = "\n".join(data_lines)
                    data_lines = []
                    try:
                        parsed = json.loads(data)
                    except ValueError:
                        continue
                    messages.extend(parsed if isinstance(parsed, list) else [parsed])
        except requests.RequestException as exc:
            raise VidIQMCPError(f"Se interrumpió la respuesta de vidIQ MCP ({type(exc).__name__}).") from exc
        if data_lines:
            try:
                parsed = json.loads("\n".join(data_lines))
                messages.extend(parsed if isinstance(parsed, list) else [parsed])
            except ValueError:
                pass
        return messages

    def _post(self, message, expected_id=None, timeout=45):
        headers = {"MCP-Protocol-Version": self.protocol_version} if self.initialized else {}
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        try:
            response = self.session.post(SERVER_URL, json=message, headers=headers, timeout=timeout, stream=True)
        except requests.RequestException as exc:
            raise VidIQMCPError(f"No se pudo conectar con vidIQ MCP ({type(exc).__name__}).") from exc
        try:
            if response.status_code >= 400:
                if response.status_code in (401, 403):
                    raise VidIQMCPError("vidIQ MCP rechazó la clave o sus permisos. Revisá la clave creada en Account Settings → MCP.")
                raise VidIQMCPError(f"vidIQ MCP respondió HTTP {response.status_code}.")
            returned_session = response.headers.get("Mcp-Session-Id", "")
            if returned_session:
                self.session_id = returned_session
            messages = self._extract_messages(response)
        finally:
            response.close()
        if expected_id is None:
            return None
        match = next((item for item in messages if item.get("id") == expected_id), None)
        if not match:
            raise VidIQMCPError("vidIQ MCP no devolvió respuesta para la operación solicitada.")
        if match.get("error"):
            detail = str(match["error"].get("message", "Error MCP"))[:240].replace(self.api_key, "[clave oculta]")
            raise VidIQMCPError(f"vidIQ MCP: {detail}")
        return match.get("result", {})

    def initialize(self):
        request_id = self._next_id()
        result = self._post({
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "initialize",
            "params": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "Reinicia-Studio", "version": "5.3"},
            },
        }, expected_id=request_id)
        negotiated = result.get("protocolVersion") if isinstance(result, dict) else None
        if negotiated:
            self.protocol_version = str(negotiated)
        self.initialized = True
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def call_tool(self, name, arguments):
        request_id = self._next_id()
        return self._post({
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }, expected_id=request_id, timeout=90)

    def list_tools(self):
        request_id = self._next_id()
        result = self._post({"jsonrpc": "2.0", "id": request_id, "method": "tools/list", "params": {}}, expected_id=request_id)
        return result.get("tools", []) if isinstance(result, dict) else []


def _extract_tool_videos(result):
    if result.get("isError"):
        blocks = result.get("content", [])
        detail = " ".join(str(block.get("text", "")) for block in blocks if isinstance(block, dict))
        raise VidIQMCPError((detail or "La herramienta de tendencias de vidIQ devolvió un error.")[:300])
    structured = result.get("structuredContent") or {}
    videos = structured.get("videos", []) if isinstance(structured, dict) else []
    if not videos:
        for block in result.get("content", []):
            if not isinstance(block, dict) or block.get("type") != "text":
                continue
            text = str(block.get("text", ""))
            try:
                parsed = json.loads(text)
            except ValueError:
                continue
            if isinstance(parsed, dict):
                videos = parsed.get("videos", parsed.get("results", []))
                if videos:
                    break
    return videos or []


def buscar_tendencias(api_key, queries, dias=30, limite=15, allow_fallback=True):
    """Fetch Spanish long-form niche trend results from vidIQ MCP."""
    phrases = [re.sub(r"\s+", " ", str(query or "")).strip() for query in (queries or [])]
    phrases = [phrase for phrase in phrases if phrase]
    if not phrases:
        raise VidIQMCPError("No hay consultas de nicho configuradas para vidIQ.")
    niche_query = "; ".join(phrases[:3])[:250]
    fallback_query = "disciplina; hábitos; procrastinación; dopamina"
    now = datetime.now(timezone.utc)
    after = (now - timedelta(days=max(1, int(dias)))).date().isoformat()
    client = VidIQMCPClient(api_key)
    videos = []
    seen_ids = set()
    try:
        client.initialize()
        for q_idx, q in enumerate((niche_query, fallback_query)):
            if q_idx == 1 and (not allow_fallback or len(videos) >= 3 or q.lower() == niche_query.lower()):
                break
            result = client.call_tool("vidiq_trending_videos", {
                "titleQuery": q,
                "videoTitleLanguage": "es",
                "videoFormat": "long",
                "sortBy": "recentVph",
                "videoPublishedAfter": after,
                "limit": max(1, min(20, int(limite))),
                "userGoal": "Encontrar tendencias y videos de alta velocidad recientes de YouTube para idear un video largo original sobre este nicho.",
            })
            for item in _extract_tool_videos(result):
                if not isinstance(item, dict):
                    continue
                vid = str(item.get("videoId", item.get("id", ""))).strip()
                if vid and vid not in seen_ids:
                    seen_ids.add(vid)
                    videos.append(item)
    finally:
        client.close()
    rows = []
    for item in videos:
        if not isinstance(item, dict):
            continue
        video_id = str(item.get("videoId", item.get("id", ""))).strip()
        title = str(item.get("videoTitle", item.get("title", ""))).strip()
        if not video_id or not title:
            continue
        published = str(item.get("videoPublishedAt", item.get("publishedAt", "")) or "")
        days_ago = None
        if published:
            try:
                when = datetime.fromisoformat(published.replace("Z", "+00:00"))
                days_ago = round(max(0, (now - when.astimezone(timezone.utc)).total_seconds()) / 86400, 1)
            except ValueError:
                pass
        try:
            views = int(item.get("viewCount") or 0)
        except (TypeError, ValueError):
            views = 0
        try:
            vph = round(float(item.get("vph") or 0), 2)
        except (TypeError, ValueError):
            vph = 0
        rows.append({
            "video_id": video_id,
            "title": title,
            "views": views,
            "dias": days_ago,
            "views_por_hora": vph,
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "fuente": "vidIQ MCP",
            "canal": str(item.get("channelTitle") or ""),
            "vph_vidiq": vph,
            "vph_reciente_orden": "recentVph",
        })
    if not rows:
        raise VidIQMCPError("vidIQ no devolvió videos para las consultas del nicho en español durante el período elegido.")
    return {
        "videos": rows,
        "nicho_consultado": niche_query,
        "periodo_dias": int(dias),
        "fuente": "vidIQ MCP",
        "nota": "Tendencias y vistas por hora estimadas por vidIQ; el orden usa la velocidad reciente. Las estimaciones dependen de la cobertura de vidIQ.",
    }
