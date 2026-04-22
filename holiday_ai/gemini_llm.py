"""Gemini text generation via REST (no extra Google SDK dependency)."""

from __future__ import annotations

import json

import httpx


class LLMGenerationError(Exception):
    def __init__(self, message: str, status_code: int | None = None, body: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.body = body


def _ends_cleanly(text: str) -> bool:
    t = (text or "").strip()
    if not t:
        return True
    return t[-1] in ".!?"


def _generate_content(
    *,
    api_key: str,
    model: str,
    system_prompt: str,
    user_text: str,
    temperature: float,
    top_p: float,
    max_output_tokens: int,
    timeout: float,
) -> tuple[str, str | None, str]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_text}]}],
        "generationConfig": {
            "temperature": temperature,
            "topP": top_p,
            "maxOutputTokens": max_output_tokens,
        },
    }

    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(url, params={"key": api_key}, json=payload)
    except httpx.RequestError as exc:
        raise LLMGenerationError(f"Could not reach Gemini API: {exc}") from exc

    body_text = response.text
    if response.status_code >= 400:
        raise LLMGenerationError(
            f"Gemini API error HTTP {response.status_code}.",
            status_code=response.status_code,
            body=body_text[:4000],
        )

    try:
        data = response.json()
    except json.JSONDecodeError as exc:
        raise LLMGenerationError(
            "Gemini returned non-JSON; cannot read completion.",
            status_code=response.status_code,
            body=body_text[:2000],
        ) from exc

    candidates = data.get("candidates") or []
    if not candidates:
        raise LLMGenerationError(
            "Gemini returned no candidates (empty or blocked). "
            f"Raw: {json.dumps(data)[:1500]}",
            status_code=response.status_code,
            body=body_text[:2000],
        )

    finish_reason = (candidates[0] or {}).get("finishReason")
    parts = ((((candidates[0] or {}).get("content") or {}).get("parts")) or [])
    chunks: list[str] = []
    for part in parts:
        if isinstance(part, dict) and "text" in part:
            chunks.append(str(part["text"]))
    result = "".join(chunks).strip()
    if not result:
        raise LLMGenerationError(
            "Gemini returned a candidate with no text parts.",
            status_code=response.status_code,
            body=body_text[:2000],
        )

    return result, (str(finish_reason) if finish_reason is not None else None), body_text


def _friendly_gemini_error(body: str | None, status_code: int | None) -> tuple[str, str | None]:
    """
    Return (headline, hint) derived from Gemini's JSON error when possible.
    Falls back to generic text when parsing fails.
    """
    if not body:
        return ("Gemini request failed.", None)

    try:
        data = json.loads(body)
    except Exception:
        return ("Gemini request failed.", None)

    err = data.get("error") if isinstance(data, dict) else None
    if not isinstance(err, dict):
        return ("Gemini request failed.", None)

    message = str(err.get("message") or "").strip()
    code = status_code or err.get("code")
    status = str(err.get("status") or "").strip()

    # Common cases
    if int(code) == 429 or status == "RESOURCE_EXHAUSTED":
        return (
            "Gemini quota/rate limit reached.",
            "Wait a bit and retry, or check your plan/billing and rate limits in Google AI Studio.",
        )
    if int(code) == 401 or status == "UNAUTHENTICATED":
        return (
            "Gemini authentication failed.",
            "Check that `GEMINI_API_KEY` is correct and enabled for the Gemini API.",
        )
    if int(code) == 403 or status == "PERMISSION_DENIED":
        return (
            "Gemini permission denied for this key/project.",
            "Ensure the Gemini API is enabled for the project and your account has access.",
        )
    if int(code) == 404 or status == "NOT_FOUND":
        return (
            "Gemini model not available for this key.",
            "Set `GEMINI_MODEL` to an available model (the app will also auto-try a few fallbacks).",
        )

    if message:
        return (f"Gemini request failed ({code}).", message)
    return (f"Gemini request failed ({code}).", None)


SYSTEM_PROMPT = """You are a senior marketing copywriter.

Your job is to write ONE short, distinctive advertising message (headline + body, or a single cohesive paragraph suitable for social or display ads).

Rules:
- Combine the holiday/campaign context with the audience profile naturally. Do not invent demographic facts beyond what the audience summary states; you may infer tone and messaging angles that fit that profile.
- Be specific and vivid; avoid generic slogans and clichés like "celebrate with us" without substance.
- Match the audience's language level and implied interests.
- Do not include bullet lists unless the user explicitly asked for a list.
- Output only the ad copy, no preamble or explanation.
- IMPORTANT: End with a complete sentence. If you are running out of space, shorten earlier sentences rather than cutting off mid-thought."""


def build_user_prompt(*, holiday_description: str, audience_title: str, audience_summary: str) -> str:
    return (
        f"Holiday / campaign context:\n{holiday_description.strip()}\n\n"
        f"Audience insight title: {audience_title.strip()}\n\n"
        f"Audience insight summary (use this as the core profile):\n{audience_summary.strip()}\n\n"
        "Write the advertising message now."
    )


def generate_marketing_copy(
    *,
    api_key: str,
    holiday_description: str,
    audience_title: str,
    audience_summary: str,
    model: str = "gemini-2.5-flash",
    timeout: float = 120.0,
) -> str:
    """
    Calls Gemini generateContent. Model default follows current stable flash naming;
    override with GEMINI_MODEL env in caller if needed.
    """
    user_text = build_user_prompt(
        holiday_description=holiday_description,
        audience_title=audience_title,
        audience_summary=audience_summary,
    )
    result, _finish_reason, _raw = _generate_content(
        api_key=api_key,
        model=model,
        system_prompt=SYSTEM_PROMPT,
        user_text=user_text,
        temperature=0.85,
        top_p=0.95,
        max_output_tokens=1024,
        timeout=timeout,
    )
    return result


def generate_marketing_copy_with_fallback(
    *,
    api_key: str,
    holiday_description: str,
    audience_title: str,
    audience_summary: str,
    preferred_model: str,
    timeout: float = 120.0,
) -> str:
    """
    Try the preferred model first, then a small set of common fallbacks.
    This handles cases where a model is not enabled/available for the key (404).
    """
    tried: list[str] = []
    candidates = [
        (preferred_model or "").strip(),
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-1.5-flash",
    ]
    for m in candidates:
        if not m or m in tried:
            continue
        tried.append(m)
        try:
            draft, finish_reason, _raw = _generate_content(
                api_key=api_key,
                model=m,
                system_prompt=SYSTEM_PROMPT,
                user_text=build_user_prompt(
                    holiday_description=holiday_description,
                    audience_title=audience_title,
                    audience_summary=audience_summary,
                ),
                temperature=0.85,
                top_p=0.95,
                max_output_tokens=1024,
                timeout=timeout,
            )

            # If Gemini cuts off, do a few quick continuation calls and stitch.
            combined = draft.strip()
            max_continuations = 3
            continuations_used = 0
            while continuations_used < max_continuations and (
                (finish_reason or "").upper() == "MAX_TOKENS" or not _ends_cleanly(combined)
            ):
                continuation_prompt = (
                    "Continue and finish the SAME ad copy below. "
                    "Output ONLY the continuation (no repeating previous text). "
                    "End with a complete sentence.\n\n"
                    f"AD COPY SO FAR:\n{combined}\n"
                )
                cont, finish_reason, _raw2 = _generate_content(
                    api_key=api_key,
                    model=m,
                    system_prompt=SYSTEM_PROMPT,
                    user_text=continuation_prompt,
                    temperature=0.5,
                    top_p=0.9,
                    max_output_tokens=256,
                    timeout=timeout,
                )
                combined = (combined.rstrip() + " " + cont.lstrip()).strip()
                continuations_used += 1

            # If it still doesn't end cleanly, ask Gemini to rewrite the full copy
            # into a complete, short final version (prevents hanging commas).
            if not _ends_cleanly(combined):
                rewrite_prompt = (
                    "Rewrite the ad copy below into ONE final version that ends with a complete sentence. "
                    "Keep the same meaning and tone, do not add new facts. "
                    "Target ~60–90 words total (headline optional).\n\n"
                    f"AD COPY TO REWRITE:\n{combined}\n"
                )
                rewritten, _fr3, _raw3 = _generate_content(
                    api_key=api_key,
                    model=m,
                    system_prompt=SYSTEM_PROMPT,
                    user_text=rewrite_prompt,
                    temperature=0.3,
                    top_p=0.9,
                    max_output_tokens=512,
                    timeout=timeout,
                )
                combined = rewritten.strip()

                # Absolute last resort: ensure the output ends with a sentence terminator.
                if combined and not _ends_cleanly(combined):
                    combined = combined.rstrip(",;:- ") + "."

            return combined

        except LLMGenerationError as exc:
            if exc.status_code == 404:
                continue
            raise
    raise LLMGenerationError(
        "Gemini models unavailable for this API key. "
        f"Tried: {', '.join(tried)}. Set GEMINI_MODEL to an available model.",
        status_code=404,
        body=None,
    )
