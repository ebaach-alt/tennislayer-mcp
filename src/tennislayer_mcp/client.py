"""Thin synchronous HTTP client over the TennisLayer /v1 API."""

from __future__ import annotations

import json
from typing import Any

import httpx

from .config import USER_AGENT, MCPConfig


class APIResponseError(RuntimeError):
    """A structured non-success response from the TennisLayer API."""

    def __init__(
        self,
        status: int,
        body: dict[str, Any],
        request_id: str | None,
        retry_after: str | None = None,
    ) -> None:
        self.status = status
        self.body = body
        self.request_id = request_id
        self.retry_after = retry_after
        payload: dict[str, Any] = {
            "status": status,
            "error": body.get("error", {"code": "internal_error"}),
            "request_id": request_id,
        }
        if retry_after:
            payload["retry_after"] = retry_after
        super().__init__(json.dumps(payload, separators=(",", ":")))


def _clean_params(params: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, bool):
            cleaned[key] = "true" if value else "false"
        else:
            cleaned[key] = value
    return cleaned


class TennisLayerClient:
    """Synchronous httpx wrapper with header-only authentication."""

    def __init__(
        self,
        config: MCPConfig | None = None,
        *,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.config = config or MCPConfig()
        self._client = httpx.Client(
            base_url=self.config.base_url,
            timeout=self.config.timeout_s,
            transport=transport,
            follow_redirects=False,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "TennisLayerClient":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
        headers.update(self.config.auth_headers())
        return headers

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            response = self._client.get(path, params=_clean_params(params or {}), headers=self._headers())
        except httpx.HTTPError:
            raise APIResponseError(
                503,
                {"error": {"code": "service_unavailable", "message": "TennisLayer API transport failed"}},
                None,
            ) from None

        request_id: Any = None
        body: Any = None
        content_type = response.headers.get("content-type", "")
        if "application/json" in content_type or response.content:
            try:
                body = response.json()
            except ValueError:
                body = None
        if isinstance(body, dict):
            request_id = body.get("request_id")
        if not request_id:
            request_id = response.headers.get("x-request-id") or None
        if isinstance(body, dict):
            if not body.get("request_id"):
                body["request_id"] = request_id
            if response.is_error:
                raise APIResponseError(
                    response.status_code,
                    body,
                    request_id,
                    response.headers.get("retry-after"),
                )
            return body
        if response.is_error:
            raise APIResponseError(
                response.status_code,
                {"error": {"code": "internal_error", "message": f"Unexpected HTTP {response.status_code}"}},
                request_id,
                response.headers.get("retry-after"),
            )
        raise APIResponseError(
            502,
            {"error": {"code": "internal_error", "message": "Expected JSON object from TennisLayer API"}},
            request_id,
        )
