"""Interactive CLI: holiday → insights list → Gemini copy."""

from __future__ import annotations

import os
import sys
import textwrap

from holiday_ai.config import load_settings
from holiday_ai.gemini_llm import LLMGenerationError, generate_marketing_copy_with_fallback
from holiday_ai.somin_client import InsightItem, SoMinAPIError, fetch_insights
from holiday_ai.gemini_llm import _friendly_gemini_error


def _print_wrapped(label: str, text: str, width: int = 88) -> None:
    print(f"\n{label}")
    print("-" * min(width, len(label) + 5))
    for line in textwrap.wrap(text, width=width) or [""]:
        print(line)


def _prompt_holiday() -> str:
    print("\nDescribe the holiday or campaign angle (e.g. St. Patrick's Day for gamers, Lunar New Year skincare).")
    raw = input("> ").strip()
    if not raw:
        print("Holiday description cannot be empty.", file=sys.stderr)
        sys.exit(1)
    return raw


def _choose_insight(insights: list[InsightItem]) -> InsightItem:
    print("\nAvailable audience insights (from SoMin):")
    print("-" * 60)
    for ins in insights:
        summary_preview = (ins.summary[:200] + "…") if len(ins.summary) > 200 else ins.summary
        print(f"\n[{ins.index}] {ins.title}")
        if ins.summary:
            for line in textwrap.wrap(summary_preview, width=88):
                print(f"    {line}")
        else:
            print("    (no summary)")

    while True:
        choice = input("\nEnter the number of the insight to use: ").strip()
        if not choice.isdigit():
            print("Please enter a positive integer matching the list.")
            continue
        n = int(choice)
        for ins in insights:
            if ins.index == n:
                return ins
        print(f"No insight with number {n}. Try again.")


def run() -> None:
    try:
        settings = load_settings()
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        sys.exit(2)

    gemini_model = (os.getenv("GEMINI_MODEL") or "gemini-2.5-flash").strip()

    holiday = _prompt_holiday()

    print("\nFetching insights from SoMin API…")
    try:
        insights = fetch_insights(
            base_url=settings.somin_api_base_url,
            token=settings.somin_api_token,
            workspace_id=settings.workspace_id,
        )
    except SoMinAPIError as exc:
        print(f"\nSoMin API error: {exc}", file=sys.stderr)
        if exc.body:
            snippet = exc.body[:800].replace("\n", " ")
            print(f"Response snippet: {snippet}", file=sys.stderr)
        sys.exit(3)

    if not insights:
        print(
            "\nNo insights returned for this workspace (empty `member` / `hydra:member`). "
            "Check WORKSPACE_ID and permissions.",
            file=sys.stderr,
        )
        sys.exit(4)

    selected = _choose_insight(insights)

    print("\nGenerating copy with Gemini…")
    try:
        copy = generate_marketing_copy_with_fallback(
            api_key=settings.gemini_api_key,
            holiday_description=holiday,
            audience_title=selected.title,
            audience_summary=selected.summary or "(no summary provided)",
            preferred_model=gemini_model,
        )
    except LLMGenerationError as exc:
        headline, hint = _friendly_gemini_error(exc.body, exc.status_code)
        print(f"\nLLM error: {headline}", file=sys.stderr)
        if hint:
            print(f"Hint: {hint}", file=sys.stderr)
        if exc.body:
            one_line = " ".join(exc.body.split())
            print(f"Details: {one_line[:1200]}", file=sys.stderr)
        sys.exit(5)

    _print_wrapped("Generated marketing text", copy)
    print()


def main() -> None:
    try:
        run()
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)


if __name__ == "__main__":
    main()
