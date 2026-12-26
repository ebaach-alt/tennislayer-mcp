"""Typed tool handlers: one HTTP request per tool, no auto-pagination."""

from __future__ import annotations

import re
from typing import Any

from .client import TennisLayerClient

MATCH_LIMIT_MIN, MATCH_LIMIT_MAX, MATCH_LIMIT_DEFAULT = 1, 500, 100
PBP_LIMIT_MIN, PBP_LIMIT_MAX, PBP_LIMIT_DEFAULT = 1, 2000, 2000

MATCH_SORTS = ("date_desc", "date_asc")
MATCH_TYPES = ("singles", "doubles")
DRAW_STAGES = ("main_draw", "qualifying", "unknown")
RELEASE_STATUSES = ("production", "beta")
LIVE_STATUSES = ("scheduled", "live", "finished")
PLAYER_TOURS = ("ATP", "WTA")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SAFE_PATH_ID_RE = re.compile(r"^[A-Za-z0-9._:-]+$")


def _check_limit(limit: int, low: int, high: int, name: str = "limit") -> int:
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")
    if not low <= limit <= high:
        raise ValueError(f"{name} must be in [{low}, {high}], got {limit}")
    return limit


def _check_enum(value: str | None, allowed: tuple[str, ...], name: str) -> str | None:
    if value is None:
        return None
    if value not in allowed:
        raise ValueError(f"{name} must be one of {list(allowed)}, got {value!r}")
    return value


def _path_id(value: str, name: str) -> str:
    text = value.strip() if isinstance(value, str) else ""
    if not text or text in {".", ".."} or not _SAFE_PATH_ID_RE.fullmatch(text):
        raise ValueError(f"{name} contains characters unsafe for an API path segment")
    return text


def _cursor(value: str | None) -> str | None:
    if value is not None and not value.strip():
        raise ValueError("cursor cannot be empty or whitespace")
    return value


def _match_list_params(
    *,
    limit: int,
    cursor: str | None,
    competition_family: str | None,
    season: int | None,
    date_from: str | None,
    date_to: str | None,
    match_type: str | None,
    draw_stage: str | None,
    has_pbp: bool | None,
    updated_since: str | None,
    sort: str,
    release_status: str,
    tour: str | None = None,
    tier: str | None = None,
    player_id: str | None = None,
) -> dict[str, Any]:
    _check_limit(limit, MATCH_LIMIT_MIN, MATCH_LIMIT_MAX)
    _check_enum(sort, MATCH_SORTS, "sort")
    _check_enum(match_type, MATCH_TYPES, "match_type")
    _check_enum(draw_stage, DRAW_STAGES, "draw_stage")
    _check_enum(release_status, RELEASE_STATUSES, "release_status")
    return {
        "limit": limit,
        "cursor": _cursor(cursor),
        "competition_family": competition_family,
        "season": season,
        "date_from": date_from,
        "date_to": date_to,
        "match_type": match_type,
        "draw_stage": draw_stage,
        "has_pbp": has_pbp,
        "updated_since": updated_since,
        "sort": sort,
        "release_status": release_status,
        "tour": tour,
        "tier": tier,
        "player_id": player_id,
    }


def get_catalog(client: TennisLayerClient) -> dict[str, Any]:
    return client.get("/v1/catalog")


def search_matches(
    client: TennisLayerClient,
    *,
    limit: int = MATCH_LIMIT_DEFAULT,
    cursor: str | None = None,
    competition_family: str | None = None,
    season: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    event_id: str | None = None,
    player_id: str | None = None,
    match_type: str | None = None,
    draw_stage: str | None = None,
    has_pbp: bool | None = None,
    updated_since: str | None = None,
    sort: str = "date_desc",
    release_status: str = "production",
    tour: str | None = None,
    tier: str | None = None,
) -> dict[str, Any]:
    params = _match_list_params(
        limit=limit, cursor=cursor, competition_family=competition_family,
        season=season, date_from=date_from, date_to=date_to,
        match_type=match_type, draw_stage=draw_stage, has_pbp=has_pbp,
        updated_since=updated_since, sort=sort, release_status=release_status,
        tour=tour, tier=tier, player_id=player_id,
    )
    params["event_id"] = event_id
    return client.get("/v1/matches", params)


def get_match(client: TennisLayerClient, *, match_id: str) -> dict[str, Any]:
    return client.get(f"/v1/matches/{_path_id(match_id, 'match_id')}")


def list_events(
    client: TennisLayerClient,
    *,
    limit: int = MATCH_LIMIT_DEFAULT,
    cursor: str | None = None,
    competition_family: str | None = None,
    season: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    release_status: str = "production",
    sort: str = "date_desc",
) -> dict[str, Any]:
    _check_limit(limit, MATCH_LIMIT_MIN, MATCH_LIMIT_MAX)
    _check_enum(sort, MATCH_SORTS, "sort")
    _check_enum(release_status, RELEASE_STATUSES, "release_status")
    return client.get("/v1/events", {
        "limit": limit, "cursor": _cursor(cursor),
        "competition_family": competition_family, "season": season,
        "date_from": date_from, "date_to": date_to,
        "release_status": release_status, "sort": sort,
    })


def get_event(client: TennisLayerClient, *, event_id: str) -> dict[str, Any]:
    return client.get(f"/v1/events/{_path_id(event_id, 'event_id')}")


def list_event_matches(
    client: TennisLayerClient,
    *,
    event_id: str,
    limit: int = MATCH_LIMIT_DEFAULT,
    cursor: str | None = None,
    competition_family: str | None = None,
    season: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    player_id: str | None = None,
    match_type: str | None = None,
    draw_stage: str | None = None,
    has_pbp: bool | None = None,
    updated_since: str | None = None,
    sort: str = "date_desc",
    release_status: str = "production",
    tour: str | None = None,
    tier: str | None = None,
) -> dict[str, Any]:
    event_id = _path_id(event_id, "event_id")
    params = _match_list_params(
        limit=limit, cursor=cursor, competition_family=competition_family,
        season=season, date_from=date_from, date_to=date_to,
        match_type=match_type, draw_stage=draw_stage, has_pbp=has_pbp,
        updated_since=updated_since, sort=sort, release_status=release_status,
        tour=tour, tier=tier, player_id=player_id,
    )
    return client.get(f"/v1/events/{event_id}/matches", params)


def get_match_pbp(
    client: TennisLayerClient,
    *,
    match_id: str,
    limit: int = PBP_LIMIT_DEFAULT,
    cursor: str | None = None,
) -> dict[str, Any]:
    match_id = _path_id(match_id, "match_id")
    _check_limit(limit, PBP_LIMIT_MIN, PBP_LIMIT_MAX)
    return client.get(f"/v1/matches/{match_id}/pbp", {"limit": limit, "cursor": _cursor(cursor)})


def search_players(
    client: TennisLayerClient,
    *,
    name: str,
    tour: str | None = None,
    limit: int = 25,
) -> dict[str, Any]:
    if not isinstance(name, str) or len(name.strip()) < 2:
        raise ValueError("name must be at least 2 characters")
    _check_enum(tour, PLAYER_TOURS, "tour")
    _check_limit(limit, 1, 100)
    return client.get("/v1/players", {"name": name.strip(), "tour": tour, "limit": limit})


def get_player(client: TennisLayerClient, *, player_id: str) -> dict[str, Any]:
    return client.get(f"/v1/players/{_path_id(player_id, 'player_id')}")


def list_event_draws(
    client: TennisLayerClient,
    *,
    event_id: str,
    match_type: str | None = None,
    draw_stage: str | None = None,
    release_status: str = "production",
) -> dict[str, Any]:
    event_id = _path_id(event_id, "event_id")
    _check_enum(match_type, MATCH_TYPES, "match_type")
    _check_enum(draw_stage, ("main_draw", "qualifying"), "draw_stage")
    _check_enum(release_status, RELEASE_STATUSES, "release_status")
    return client.get(f"/v1/events/{event_id}/draws", {
        "match_type": match_type, "draw_stage": draw_stage,
        "release_status": release_status,
    })


def get_draw(
    client: TennisLayerClient,
    *,
    draw_id: str,
    version: int | None = None,
) -> dict[str, Any]:
    draw_id = _path_id(draw_id, "draw_id")
    if version is not None and (isinstance(version, bool) or not isinstance(version, int) or version < 1):
        raise ValueError(f"version must be an integer >= 1, got {version!r}")
    return client.get(f"/v1/draws/{draw_id}", {"version": version})


def get_live_matches(
    client: TennisLayerClient,
    *,
    date: str | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    if date is not None and not _DATE_RE.fullmatch(date):
        raise ValueError("date must be YYYY-MM-DD")
    _check_enum(status, LIVE_STATUSES, "status")
    return client.get("/v1/live/matches", {"date": date, "status": status})
