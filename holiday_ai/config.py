import os
from dataclasses import dataclass

from dotenv import load_dotenv

from holiday_ai.util_urls import normalize_somin_api_origin


@dataclass(frozen=True)
class Settings:
    somin_api_base_url: str
    somin_api_token: str
    workspace_id: int
    gemini_api_key: str


def _resolve_somin_origin() -> str:
    """Prefer SOMIN_API_BASE_URL; else SOMIN_DOCS_URL / SOMIN_OPENAPI_URL (e.g. browser link to /api#)."""
    raw = (os.getenv("SOMIN_API_BASE_URL") or "").strip()
    if not raw:
        raw = (os.getenv("SOMIN_DOCS_URL") or os.getenv("SOMIN_OPENAPI_URL") or "").strip()
    return normalize_somin_api_origin(raw)


def load_settings() -> Settings:
    # For CLI apps, it's common to treat `.env` as the source of truth during local runs.
    # `override=True` avoids confusing behavior when the parent shell has stale variables set.
    load_dotenv(override=True)

    base = _resolve_somin_origin()
    token = (os.getenv("SOMIN_API_TOKEN") or "").strip()
    ws_raw = (os.getenv("WORKSPACE_ID") or "").strip()
    gemini = (os.getenv("GEMINI_API_KEY") or "").strip()

    missing = []
    if not base:
        missing.append(
            "SOMIN_API_BASE_URL (or SOMIN_DOCS_URL / SOMIN_OPENAPI_URL with your full https://…/api# link)"
        )
    if not token:
        missing.append("SOMIN_API_TOKEN")
    if not ws_raw:
        missing.append("WORKSPACE_ID")
    if not gemini:
        missing.append("GEMINI_API_KEY")

    if missing:
        raise ValueError(
            "Missing required environment variables: "
            + ", ".join(missing)
            + ". Copy .env.example to .env and fill in values."
        )

    try:
        workspace_id = int(ws_raw)
    except ValueError as exc:
        raise ValueError("WORKSPACE_ID must be an integer.") from exc

    return Settings(
        somin_api_base_url=base.rstrip("/"),
        somin_api_token=token,
        workspace_id=workspace_id,
        gemini_api_key=gemini,
    )
