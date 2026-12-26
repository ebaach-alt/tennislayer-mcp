<!-- mcp-name: com.tennislayer/tennis -->
# tennislayer-mcp

Official Model Context Protocol (MCP) server for the [TennisLayer](https://tennislayer.com) v1 tennis data API.

Every tool maps 1-to-1 to a read-only `/v1` API call over HTTPS, preserves opaque pagination cursors verbatim, and passes your API key only in the `X-API-Key` header (never as a tool argument).

## Install & Run

```bash
uvx tennislayer-mcp
# or
pip install tennislayer-mcp
tennislayer-mcp
```

## Claude Desktop / MCP Client Config

```json
{
  "mcpServers": {
    "tennislayer": {
      "command": "uvx",
      "args": ["tennislayer-mcp"],
      "env": {
        "TENNISLAYER_API_KEY": "tennislayer_..."
      }
    }
  }
}
```

Get a Free API key (5,000 request units/month across all 20 competition families, point-by-point, and live scores) at [tennislayer.com](https://tennislayer.com/login.html).

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `TENNISLAYER_API_KEY` | *(required for keyed routes)* | Your TennisLayer API key |
| `TENNISLAYER_BASE_URL` | `https://api.tennislayer.com` | API origin (HTTPS required for non-loopback hosts) |
| `TENNISLAYER_MCP_TIMEOUT_S` | `15` | Per-request HTTP timeout in seconds |

## Tools

- `get_catalog` — `GET /v1/catalog`
- `search_matches` — `GET /v1/matches` (supports `competition_family`, `season`, `player_id`, `event_id`, `has_pbp`, `cursor`, etc.)
- `get_match` — `GET /v1/matches/{match_id}`
- `get_match_pbp` — `GET /v1/matches/{match_id}/pbp`
- `list_events`, `get_event`, `list_event_matches` — `/v1/events`
- `search_players`, `get_player` — `/v1/players`
- `list_event_draws`, `get_draw` — `/v1/events/{event_id}/draws`, `/v1/draws/{draw_id}` *(current-forward beta from 2026-09-09 onward; pass `release_status="beta"`)*
- `get_live_matches` — `GET /v1/live/matches`

> **Beta families & qualifying:** List tools default to `release_status="production"`. Pass `release_status="beta"` for `wta_125`, `wta_itf`, `itf_junior`, `atp_team_events`, `wta_team_events`, and all qualifying rows.
