#!/usr/bin/env python3
"""
MCP Colab Live Bridge v1.1 (Hardened Fail-Closed Auth)
======================================================
Servidor MCP para comunicarse con un runtime Colab autenticado mediante Bearer Token
(obligatorio en COLAB_TUNNEL_TOKEN) y transporte HTTPS (o localhost para desarrollo local).
"""

import hmac
import os
import sys
from urllib.parse import urlparse

import httpx
try:
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:
    from mcp.server.fastmcp import FastMCP

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

server = FastMCP("Antigravity-Colab-Live")

COLAB_TUNNEL_URL = os.environ.get("COLAB_TUNNEL_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT = 60.0


def _validate_tunnel_url(url: str) -> str:
    parsed = urlparse(url.strip())
    is_local = parsed.hostname in ("127.0.0.1", "localhost", "::1")
    if parsed.scheme != "https" and not (parsed.scheme == "http" and is_local):
        raise ValueError("Fail-closed: remote Colab tunnels MUST use https:// (http:// allowed only for localhost)")
    return url.rstrip("/")


def _require_tunnel_token() -> str:
    token = os.environ.get("COLAB_TUNNEL_TOKEN", "").strip()
    if len(token) < 16:
        raise PermissionError(
            "Fail-closed: COLAB_TUNNEL_TOKEN env var is missing or too short (<16 chars); refusing unauthenticated tunnel call."
        )
    return token


def verify_tunnel_request_token(provided_header: str, expected_token: str) -> bool:
    """Helper simétrico para el servidor Colab receptor: comparación en tiempo constante."""
    if not expected_token or not provided_header:
        return False
    prefix = "Bearer "
    if not provided_header.startswith(prefix):
        return False
    supplied = provided_header[len(prefix):].strip()
    return hmac.compare_digest(supplied.encode("utf-8"), expected_token.encode("utf-8"))


@server.tool(name="set_tunnel")
def colab_set_tunnel(url: str) -> str:
    """Configura la URL HTTPS del túnel autenticado (o http://localhost)."""
    global COLAB_TUNNEL_URL
    COLAB_TUNNEL_URL = _validate_tunnel_url(url)
    return f"[OK] Colab tunnel URL set to: {COLAB_TUNNEL_URL}"


@server.tool(name="ping_hw")
async def colab_ping_hardware() -> str:
    """Consulta la GPU/TPU activa en Colab enviando Bearer token obligatorio."""
    token = _require_tunnel_token()
    url = _validate_tunnel_url(COLAB_TUNNEL_URL)
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            resp = await client.get(
                f"{url}/hardware",
                headers={"Authorization": f"Bearer {token}"},
            )
            resp.raise_for_status()
            return f"[OK] Colab hardware response:\n{resp.text}"
        except Exception as e:
            return f"[ERROR] Colab ping failed: {type(e).__name__}"


@server.tool(name="eval_code")
async def colab_eval_code(python_code: str) -> str:
    """Envía código a un endpoint Colab /eval protegido por Bearer token fail-closed."""
    token = _require_tunnel_token()
    url = _validate_tunnel_url(COLAB_TUNNEL_URL)
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            resp = await client.post(
                f"{url}/eval",
                headers={"Authorization": f"Bearer {token}"},
                json={"code": python_code},
            )
            resp.raise_for_status()
            return f"[OK] Colab eval stdout:\n{resp.text}"
        except Exception as e:
            return f"[ERROR] Colab eval failed: {type(e).__name__}"
