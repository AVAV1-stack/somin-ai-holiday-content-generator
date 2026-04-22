"""HTTP client for SoMin GET /api/insights (JSON-LD / Hydra)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class InsightItem:
    """Single audience insight row for display and prompting."""

    index: int
    title: str
    summary: str
    raw: dict[str, Any]


class SoMinAPIError(Exception):
    """Raised when the SoMin API returns an error response."""

    def __init__(self, message: str, status_code: int | None = None, body: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.body = body


def _extract_member(payload: dict[str, Any]) -> list[Any]:
    """API Platform may use `member` or `hydra:member` depending on context."""
    member = payload.get("member")
    if isinstance(member, list):
        return member
    hydra = payload.get("hydra:member")
    if isinstance(hydra, list):
        return hydra
    return []


def _as_str(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return str(value)


def fetch_insights(
    *,
    base_url: str,
    token: str,
    workspace_id: int,
    timeout: float = 60.0,
) -> list[InsightItem]:
    """
    GET /api/insights?workspace=<id> with Bearer auth.
    Parses application/ld+json and builds a flat list with title/summary.
    """
    url = f"{base_url.rstrip('/')}/api/insights"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/ld+json, application/json",
    }
    params = {"workspace": workspace_id}

    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.get(url, headers=headers, params=params)
    except httpx.RequestError as exc:
        raise SoMinAPIError(
            f"Network error calling SoMin API: {exc}",
            status_code=None,
            body=None,
        ) from exc

    body_text = response.text

    if response.status_code == 401:
        raise SoMinAPIError(
            "SoMin API returned 401 Unauthorized. Your JWT may be expired — request a new token.",
            status_code=401,
            body=body_text,
        )
    if response.status_code == 422:
        raise SoMinAPIError(
            "SoMin API returned 422 Unprocessable Entity (invalid parameters). "
            "Check WORKSPACE_ID and query parameters.",
            status_code=422,
            body=body_text,
        )
    if response.status_code == 429:
        raise SoMinAPIError(
            "SoMin API returned 429 Too Many Requests. Wait and retry.",
            status_code=429,
            body=body_text,
        )
    if response.status_code >= 400:
        raise SoMinAPIError(
            f"SoMin API error HTTP {response.status_code}.",
            status_code=response.status_code,
            body=body_text,
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise SoMinAPIError(
            "SoMin API returned a non-JSON body; cannot parse insights.",
            status_code=response.status_code,
            body=body_text[:2000],
        ) from exc

    if not isinstance(payload, dict):
        raise SoMinAPIError(
            "Unexpected SoMin response: top-level JSON is not an object.",
            status_code=response.status_code,
            body=body_text[:2000],
        )

    raw_items = _extract_member(payload)
    insights: list[InsightItem] = []

    for i, item in enumerate(raw_items, start=1):
        if not isinstance(item, dict):
            continue
        title = _as_str(item.get("title")).strip() or f"Insight {i}"
        summary = _as_str(item.get("summary")).strip()
        insights.append(InsightItem(index=i, title=title, summary=summary, raw=item))

    return insights
