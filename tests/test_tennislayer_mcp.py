"""Tests for the standalone tennislayer-mcp package."""

from __future__ import annotations

import httpx
import pytest

from tennislayer_mcp import tools
from tennislayer_mcp.client import TennisLayerClient
from tennislayer_mcp.config import DEFAULT_BASE_URL, MCPConfig


def test_defaults_and_env_loading():
    cfg = MCPConfig.from_env({})
    assert cfg.base_url == "https://api.tennislayer.com"
    assert DEFAULT_BASE_URL == "https://api.tennislayer.com"
    assert cfg.api_key == ""

    cfg2 = MCPConfig.from_env({"TENNISLAYER_API_KEY": "tennislayer_abc"})
    assert cfg2.auth_headers() == {"X-API-Key": "tennislayer_abc"}

    with pytest.raises(ValueError):
        MCPConfig(base_url="http://api.tennislayer.com", api_key="tennislayer_abc")


def test_tools_reject_dot_segments_and_pass_player_id():
    seen = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append((req.url.path, dict(req.url.params), req.headers.get("x-api-key")))
        return httpx.Response(200, json={"data": [], "request_id": "r1"}, request=req)

    cfg = MCPConfig(base_url="https://api.tennislayer.com", api_key="tennislayer_test")
    with TennisLayerClient(cfg, transport=httpx.MockTransport(handler)) as client:
        for bad in (".", "..", "a/b", "a%2fb", ""):
            with pytest.raises(ValueError):
                tools.get_match(client, match_id=bad)
            with pytest.raises(ValueError):
                tools.get_player(client, player_id=bad)

        tools.search_matches(client, player_id="tp1_1234567890abcdef", limit=10)
        tools.search_players(client, name="Zverev", tour="ATP")
        tools.get_player(client, player_id="tp1_1234567890abcdef")

    assert seen[0] == ("/v1/matches", {"limit": "10", "sort": "date_desc", "release_status": "production", "player_id": "tp1_1234567890abcdef"}, "tennislayer_test")
    assert seen[1] == ("/v1/players", {"name": "Zverev", "tour": "ATP", "limit": "25"}, "tennislayer_test")
    assert seen[2] == ("/v1/players/tp1_1234567890abcdef", {}, "tennislayer_test")


def test_m17_allow_remote_configures_host_and_transport_security():
    from tennislayer_mcp.server import create_mcp_server

    cfg = MCPConfig(base_url="https://api.tennislayer.com", api_key="tennislayer_test")
    local_srv = create_mcp_server(cfg, host="127.0.0.1", port=8331, allow_remote=False)
    assert local_srv.settings.host == "127.0.0.1"
    assert local_srv.settings.port == 8331
    assert local_srv.settings.transport_security is not None
    assert local_srv.settings.transport_security.enable_dns_rebinding_protection is True

    remote_srv = create_mcp_server(cfg, host="0.0.0.0", port=9000, allow_remote=True)
    assert remote_srv.settings.host == "0.0.0.0"
    assert remote_srv.settings.port == 9000
    assert remote_srv.settings.transport_security is not None
    assert remote_srv.settings.transport_security.enable_dns_rebinding_protection is False
