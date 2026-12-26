"""Configuration for the TennisLayer MCP server.

The API key is read from the environment and sent only in the `X-API-Key`
header. It is never accepted as a tool argument or placed in URLs or bodies.
"""

from __future__ import annotations

import ipaddress
import math
import os
from dataclasses import dataclass
from typing import Mapping
from urllib.parse import urlsplit

DEFAULT_BASE_URL = "https://api.tennislayer.com"
DEFAULT_TIMEOUT_S = 15.0
USER_AGENT = "tennislayer-mcp/0.1.1"


def is_loopback_host(host: str | None) -> bool:
    if not host:
        return False
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def validate_base_url(value: str, *, has_key: bool) -> str:
    text = value.strip().rstrip("/")
    parts = urlsplit(text)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("API base URL must be an absolute HTTP(S) origin")
    if parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError("API base URL cannot contain credentials, query, or fragment")
    if parts.path not in {"", "/"}:
        raise ValueError("API base URL must be an origin without a path")
    if has_key and parts.scheme != "https" and not is_loopback_host(parts.hostname):
        raise ValueError("Refusing to send an API key over cleartext to a non-loopback host")
    return text


@dataclass(frozen=True)
class MCPConfig:
    """Connection settings for the TennisLayer /v1 API."""

    base_url: str = DEFAULT_BASE_URL
    api_key: str = ""
    timeout_s: float = DEFAULT_TIMEOUT_S

    def __post_init__(self) -> None:
        validated = validate_base_url(self.base_url, has_key=bool(self.api_key))
        object.__setattr__(self, "base_url", validated)
        if not math.isfinite(self.timeout_s) or self.timeout_s <= 0:
            raise ValueError("MCP timeout must be a finite positive number")

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "MCPConfig":
        source = env if env is not None else os.environ
        base_url = (
            (source.get("TENNISLAYER_MCP_BASE_URL") or "").strip()
            or (source.get("TENNISLAYER_BASE_URL") or "").strip()
            or DEFAULT_BASE_URL
        ).rstrip("/")
        api_key = (
            (source.get("TENNISLAYER_MCP_API_KEY") or "").strip()
            or (source.get("TENNISLAYER_API_KEY") or "").strip()
        )
        raw_timeout = (source.get("TENNISLAYER_MCP_TIMEOUT_S") or "").strip()
        try:
            timeout_s = float(raw_timeout) if raw_timeout else DEFAULT_TIMEOUT_S
        except ValueError:
            timeout_s = DEFAULT_TIMEOUT_S
        if not math.isfinite(timeout_s) or timeout_s <= 0:
            timeout_s = DEFAULT_TIMEOUT_S
        return cls(base_url=base_url, api_key=api_key, timeout_s=timeout_s)

    def auth_headers(self) -> dict[str, str]:
        if self.api_key:
            return {"X-API-Key": self.api_key}
        return {}
