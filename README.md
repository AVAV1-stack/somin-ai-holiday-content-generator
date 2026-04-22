# AI Holiday Content Generator

Small CLI that (1) asks for a holiday or campaign angle, (2) loads audience **insights** from the SoMin API (`GET /api/insights`), (3) lets you pick an insight by number, and (4) asks **Google Gemini** to write ad copy that merges the holiday context with the selected audience summary.

## Prerequisites

- Python **3.11+** (3.12 recommended)
- Valid **SoMin** JWT and workspace id
- The **HTTPS origin** of your SoMin deployment (see below — the PDF only documents path `/api`, not the hostname)
- **Gemini** API key ([Google AI Studio](https://aistudio.google.com/apikey))

## Environment variables

| Variable | Description |
|----------|-------------|
| `SOMIN_API_BASE_URL` | **Origin** of the API (e.g. `https://analytics.example.com`). The client calls `{origin}/api/insights`. You may paste a longer URL; only scheme + host (and port) are kept. |
| `SOMIN_DOCS_URL` | **Optional alternative** if `SOMIN_API_BASE_URL` is empty. Set to the full browser URL of the OpenAPI UI (the assignment mentions `/api#`), e.g. `https://analytics.example.com/api#`. Same as `SOMIN_OPENAPI_URL`. |
| `SOMIN_API_TOKEN` | JWT sent as `Authorization: Bearer …` |
| `WORKSPACE_ID` | Integer workspace id (required query parameter `workspace`) |
| `GEMINI_API_KEY` | Google Gemini API key |
| `GEMINI_MODEL` | Optional. Default `gemini-2.5-flash` (the CLI will auto-fallback if a model returns 404). |

**Do not commit secrets.** Copy `.env.example` to `.env` and fill values locally. If credentials were ever pasted into a chat or ticket, rotate them.

### Finding the API hostname when you only have `/api` in the PDF

The integration guide describes routes relative to **`/api`** (e.g. `GET /api/insights`). The **host** is deployment-specific and is not in that excerpt. Use one of these:

1. **Swagger / OpenAPI tab** — If your manager or invite email gave you a link to the docs (same document mentions HTML at `/api#`), copy that entire URL into `SOMIN_DOCS_URL`. The CLI strips it to `https://hostname` and calls `https://hostname/api/insights`.
2. **JWT payload** — Decode the middle segment of your JWT (e.g. [jwt.io](https://jwt.io), offline) and check the **`iss`** (issuer) field. Sometimes it is an `https://…` URL whose host matches the API; if it is only an auth server, ask SoMin for the analytics API origin.
3. **Your contact** — Ask: “What is the base URL (origin) for HTTPS requests to `GET /api/insights`?”

Without the correct origin, requests cannot succeed; the token alone is not enough.

## Local setup

```bash
cd "Somin.ai holiday project"
python -m venv .venv
```

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your real values
python -m holiday_ai.main
```

**macOS / Linux:**

```bash
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env
python -m holiday_ai.main
```

Follow the prompts: holiday text → choose an insight number → read the generated copy.

## Docker

Build:

```bash
docker build -t holiday-ai-gen .
```

Run (recommended: mount an env file — do not bake secrets into the image):

```bash
docker run --rm -it --env-file .env holiday-ai-gen
```

The image uses a multi-stage build: dependencies are installed in a first stage, then only the slim runtime and installed packages are copied to the final image.

## Project layout

| Module | Role |
|--------|------|
| `holiday_ai/config.py` | Load and validate settings from the environment |
| `holiday_ai/somin_client.py` | `GET /api/insights`, JSON-LD parsing (`member` / `hydra:member`), HTTP errors |
| `holiday_ai/gemini_llm.py` | System + user prompt, Gemini REST `generateContent` |
| `holiday_ai/cli.py` | User flow and friendly error messages |

## Error handling

- **401 / 422 / 429 / other HTTP** from SoMin: clear message and a short response snippet on stderr; process exits with a non-zero code.
- **Network failures** (SoMin or Gemini): wrapped message, no bare stack trace for expected failures.
- **Empty insight list**: explains that the collection was empty and suggests checking workspace / permissions.

## Screenshot / recording

After a successful local run, capture a terminal screenshot or short screen recording for your submission (GIF or MP4).

## License

Submitted as a hiring assignment; treat as private unless you choose otherwise.
