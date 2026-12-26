"""FastMCP server wiring for TennisLayer."""

from __future__ import annotations

import argparse
from contextlib import asynccontextmanager
from typing import Annotated, Any, Callable

from pydantic import Field

from . import tools as handlers
from .client import TennisLayerClient
from .config import MCPConfig, is_loopback_host


def _require_fastmcp() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise RuntimeError("The 'mcp' package is required to run tennislayer-mcp.") from exc
    return FastMCP


def create_mcp_server(
    config: MCPConfig | None = None,
    *,
    client_factory: Callable[[MCPConfig], TennisLayerClient] | None = None,
    host: str = "127.0.0.1",
    port: int = 8331,
    allow_remote: bool = False,
) -> Any:
    FastMCP = _require_fastmcp()
    resolved = config or MCPConfig.from_env()
    make_client = client_factory or (lambda cfg: TennisLayerClient(cfg))
    shared = make_client(resolved)

    @asynccontextmanager
    async def lifespan(_server: Any):
        try:
            yield {}
        finally:
            shared.close()

    transport_security = None
    if allow_remote and not is_loopback_host(host):
        try:
            from mcp.server.transport_security import TransportSecuritySettings
            transport_security = TransportSecuritySettings(enable_dns_rebinding_protection=False)
        except ImportError:
            transport_security = None

    server = FastMCP(
        "tennislayer",
        stateless_http=True,
        json_response=True,
        host=host,
        port=port,
        transport_security=transport_security,
        lifespan=lifespan,
    )

    @server.tool(description="Read-only product catalog (GET /v1/catalog). No API key needed.")
    def get_catalog() -> dict[str, Any]:
        return handlers.get_catalog(shared)

    @server.tool(description="Search historical matches (GET /v1/matches). Returns one page; follow next_cursor explicitly.")
    def search_matches(
        limit: Annotated[int, Field(ge=1, le=500, description="Page size, 1..500.")] = 100,
        cursor: Annotated[str | None, Field(description="Opaque cursor from a previous next_cursor.")] = None,
        competition_family: Annotated[str | None, Field(description="Competition family, e.g. atp_grand_slam, wta_1000.")] = None,
        season: Annotated[int | None, Field(description="Season year, e.g. 2026.")] = None,
        date_from: Annotated[str | None, Field(description="Earliest date, YYYY-MM-DD.")] = None,
        date_to: Annotated[str | None, Field(description="Latest date, YYYY-MM-DD.")] = None,
        event_id: Annotated[str | None, Field(description="Tournament edition id.")] = None,
        player_id: Annotated[str | None, Field(description="Canonical player id (tp1_...).")] = None,
        match_type: Annotated[str | None, Field(description="singles|doubles.")] = None,
        draw_stage: Annotated[str | None, Field(description="main_draw|qualifying|historical_stage_unencoded|unknown.")] = None,
        has_pbp: Annotated[bool | None, Field(description="Filter by point-by-point availability.")] = None,
        updated_since: Annotated[str | None, Field(description="RFC3339 UTC timestamp.")] = None,
        sort: Annotated[str, Field(description="date_desc|date_asc.")] = "date_desc",
        release_status: Annotated[str, Field(description="production|beta. Use beta for wta_125, wta_itf, itf_junior, team events, qualifying and draws.")] = "production",
        tour: Annotated[str | None, Field(description="Informational tour filter.")] = None,
        tier: Annotated[str | None, Field(description="Informational tier filter.")] = None,
    ) -> dict[str, Any]:
        return handlers.search_matches(
            shared, limit=limit, cursor=cursor, competition_family=competition_family,
            season=season, date_from=date_from, date_to=date_to, event_id=event_id,
            player_id=player_id, match_type=match_type, draw_stage=draw_stage,
            has_pbp=has_pbp, updated_since=updated_since, sort=sort,
            release_status=release_status, tour=tour, tier=tier,
        )

    @server.tool(description="Fetch one historical match (GET /v1/matches/{match_id}).")
    def get_match(match_id: Annotated[str, Field(description="Canonical match id (tm1_...).")]) -> dict[str, Any]:
        return handlers.get_match(shared, match_id=match_id)

    @server.tool(description="Fetch point-by-point data for a match (GET /v1/matches/{match_id}/pbp).")
    def get_match_pbp(
        match_id: Annotated[str, Field(description="Canonical match id.")],
        limit: Annotated[int, Field(ge=1, le=2000, description="Page size, 1..2000.")] = 2000,
        cursor: Annotated[str | None, Field(description="Opaque cursor from a previous next_cursor.")] = None,
    ) -> dict[str, Any]:
        return handlers.get_match_pbp(shared, match_id=match_id, limit=limit, cursor=cursor)

    @server.tool(description="List tournament editions (GET /v1/events).")
    def list_events(
        limit: Annotated[int, Field(ge=1, le=500, description="Page size, 1..500.")] = 100,
        cursor: Annotated[str | None, Field(description="Opaque cursor.")] = None,
        competition_family: Annotated[str | None, Field(description="Competition family filter.")] = None,
        season: Annotated[int | None, Field(description="Season year.")] = None,
        date_from: Annotated[str | None, Field(description="Earliest date, YYYY-MM-DD.")] = None,
        date_to: Annotated[str | None, Field(description="Latest date, YYYY-MM-DD.")] = None,
        release_status: Annotated[str, Field(description="production|beta. Use beta for wta_125, wta_itf, itf_junior, team events, qualifying and draws.")] = "production",
        sort: Annotated[str, Field(description="date_desc|date_asc.")] = "date_desc",
    ) -> dict[str, Any]:
        return handlers.list_events(
            shared, limit=limit, cursor=cursor, competition_family=competition_family,
            season=season, date_from=date_from, date_to=date_to,
            release_status=release_status, sort=sort,
        )

    @server.tool(description="Fetch one tournament edition (GET /v1/events/{event_id}).")
    def get_event(event_id: Annotated[str, Field(description="Tournament edition id.")]) -> dict[str, Any]:
        return handlers.get_event(shared, event_id=event_id)

    @server.tool(description="List matches in one tournament edition (GET /v1/events/{event_id}/matches).")
    def list_event_matches(
        event_id: Annotated[str, Field(description="Tournament edition id.")],
        limit: Annotated[int, Field(ge=1, le=500, description="Page size, 1..500.")] = 100,
        cursor: Annotated[str | None, Field(description="Opaque cursor.")] = None,
        player_id: Annotated[str | None, Field(description="Canonical player id.")] = None,
        match_type: Annotated[str | None, Field(description="singles|doubles.")] = None,
        draw_stage: Annotated[str | None, Field(description="main_draw|qualifying|historical_stage_unencoded|unknown.")] = None,
        has_pbp: Annotated[bool | None, Field(description="Filter by PBP availability.")] = None,
        sort: Annotated[str, Field(description="date_desc|date_asc.")] = "date_desc",
        release_status: Annotated[str, Field(description="production|beta. Use beta for wta_125, wta_itf, itf_junior, team events, qualifying and draws.")] = "production",
    ) -> dict[str, Any]:
        return handlers.list_event_matches(
            shared, event_id=event_id, limit=limit, cursor=cursor, player_id=player_id,
            match_type=match_type, draw_stage=draw_stage, has_pbp=has_pbp,
            sort=sort, release_status=release_status,
        )

    @server.tool(description="Search canonical players by name (GET /v1/players).")
    def search_players(
        name: Annotated[str, Field(min_length=2, description="Player name query (min 2 chars).")],
        tour: Annotated[str | None, Field(description="ATP|WTA.")] = None,
        limit: Annotated[int, Field(ge=1, le=100, description="Page size, 1..100.")] = 25,
    ) -> dict[str, Any]:
        return handlers.search_players(shared, name=name, tour=tour, limit=limit)

    @server.tool(description="Fetch one canonical player (GET /v1/players/{player_id}).")
    def get_player(player_id: Annotated[str, Field(description="Canonical player id (tp1_...).")]) -> dict[str, Any]:
        return handlers.get_player(shared, player_id=player_id)

    @server.tool(description="List draws for an event (GET /v1/events/{event_id}/draws). Current-forward beta from 2026-09-09 onward; pass release_status='beta'.")
    def list_event_draws(
        event_id: Annotated[str, Field(description="Tournament edition id.")],
        match_type: Annotated[str | None, Field(description="singles|doubles.")] = None,
        draw_stage: Annotated[str | None, Field(description="main_draw|qualifying.")] = None,
        release_status: Annotated[str, Field(description="production|beta. Use beta for wta_125, wta_itf, itf_junior, team events, qualifying and draws.")] = "production",
    ) -> dict[str, Any]:
        return handlers.list_event_draws(
            shared, event_id=event_id, match_type=match_type,
            draw_stage=draw_stage, release_status=release_status,
        )

    @server.tool(description="Fetch one complete draw sheet (GET /v1/draws/{draw_id}).")
    def get_draw(
        draw_id: Annotated[str, Field(description="Draw id.")],
        version: Annotated[int | None, Field(ge=1, description="Draw version >= 1.")] = None,
    ) -> dict[str, Any]:
        return handlers.get_draw(shared, draw_id=draw_id, version=version)

    @server.tool(description="Fetch live match snapshots (GET /v1/live/matches).")
    def get_live_matches(
        date: Annotated[str | None, Field(description="UTC calendar date, YYYY-MM-DD.")] = None,
        status: Annotated[str | None, Field(description="scheduled|live|finished.")] = None,
    ) -> dict[str, Any]:
        return handlers.get_live_matches(shared, date=date, status=status)

    return server


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="TennisLayer MCP server (read-only /v1 API client).")
    parser.add_argument("--transport", choices=("stdio", "streamable-http"), default="stdio")
    parser.add_argument("--base-url", default=None, help="Override TENNISLAYER_BASE_URL.")
    parser.add_argument("--host", default="127.0.0.1", help="Streamable HTTP bind host (loopback by default).")
    parser.add_argument("--port", type=int, default=8331, help="Streamable HTTP bind port.")
    parser.add_argument("--allow-remote", action="store_true", help="Allow binding Streamable HTTP on non-loopback host.")
    args = parser.parse_args(argv)

    config = MCPConfig.from_env()
    if args.base_url:
        config = MCPConfig(base_url=args.base_url.rstrip("/"), api_key=config.api_key, timeout_s=config.timeout_s)

    if args.transport == "streamable-http":
        if not is_loopback_host(args.host) and not args.allow_remote:
            raise SystemExit("Refusing to bind unauthenticated Streamable HTTP on non-loopback host without --allow-remote.")
        server = create_mcp_server(
            config,
            host=args.host,
            port=args.port,
            allow_remote=args.allow_remote,
        )
        server.run(transport="streamable-http")
        return
    create_mcp_server(config).run(transport="stdio")
