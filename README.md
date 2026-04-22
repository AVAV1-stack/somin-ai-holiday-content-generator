# AI Holiday Content Generator

CLI tool that:

- asks for a **holiday / campaign angle**
- fetches **audience insights** from the real **SoMin API** (`GET /api/insights?workspace=…`)
- lets you select an insight (title + summary)
- generates a **unique ad message** with **Gemini**, combining holiday context + the chosen audience profile

## Prerequisites

- Python **3.11+** (3.12 recommended)
- Valid **SoMin** JWT and workspace id
- SoMin API base URL (for this assignment: `https://cloud.somin.ai`)
- **Gemini** API key ([Google AI Studio](https://aistudio.google.com/apikey))

## Environment variables

| Variable | Description |
|----------|-------------|
| `SOMIN_API_BASE_URL` | SoMin API origin. Set to `https://cloud.somin.ai` |
| `SOMIN_API_TOKEN` | JWT sent as `Authorization: Bearer …` |
| `WORKSPACE_ID` | Integer workspace id (required query parameter `workspace`) |
| `GEMINI_API_KEY` | Google Gemini API key |
| `GEMINI_MODEL` | Optional. Default `gemini-2.5-flash` (the CLI will auto-fallback if a model returns 404). |

**Do not commit secrets.** Copy `.env.example` to `.env` and fill values locally. If credentials were ever pasted into a chat or ticket, rotate them.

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

## How this meets the evaluation criteria

- **Functionality**: authenticates to SoMin with Bearer JWT, parses JSON-LD (`member` / `hydra:member`), then generates copy via Gemini.
- **Code quality**: SoMin client (`holiday_ai/somin_client.py`), LLM logic (`holiday_ai/gemini_llm.py`), and CLI (`holiday_ai/cli.py`) are separated.
- **Error handling**: handles common SoMin errors (401/422/429), network errors, and Gemini errors with readable messages.
- **Prompt engineering**: prompt injects holiday context + selected insight summary and constrains output to ad copy only.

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
