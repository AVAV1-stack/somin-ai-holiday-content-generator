"""Normalize SoMin host: docs often only show path `/api`; users may paste a full /api# link."""

from __future__ import annotations

from urllib.parse import urlparse


def normalize_somin_api_origin(value: str) -> str:
    """
    Return scheme + netloc only. Accepts e.g.:
    - https://analytics.example.com
    - https://analytics.example.com/
    - https://analytics.example.com/api
    - https://analytics.example.com/api#
    The HTTP client then calls {origin}/api/insights.
    """
    v = (value or "").strip()
    if not v:
        return ""
    if not v.lower().startswith(("http://", "https://")):
        v = "https://" + v.lstrip("/")
    parsed = urlparse(v)
    if not parsed.scheme or not parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
