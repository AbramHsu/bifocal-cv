# Bifocal — Dual-Lens Resume Optimizer

[简体中文](README.md) | English

> Two lenses. Zero fabrication.

> Need an in-depth human review? See [Contact](#contact) at the end.

A self-hosted, single-user resume optimizer. Upload your resume, paste a job description, and get an exportable, fact-checked rewrite.

## What it does

The whole flow revolves around one "session":

1. Upload a PDF / DOCX / TXT resume; it is parsed into structured content. You can also paste plain text.
2. Paste a JD; must-haves, nice-to-haves, and hard constraints are extracted, and you can correct them by hand.
3. Add company/team context that the JD does not mention but that works in your favor (optional).
4. Get a dual-lens analysis: a recruiter/ATS screening view and a hiring-manager competitiveness view, each scored separately, with evidence-backed matches and severity-ranked gaps.
5. Fill in a one-page supplement for the key gaps; only what you confirm as true is used.
6. Generate the rewritten resume, fact-check it, and export DOCX / PDF.
7. Read interview preparation advice: priority gaps, likely questions, and a capability plan.

## Screenshot

> Screenshot placeholder: save a UI screenshot as `docs/screenshot.png` before release, then replace the line below with an image reference.
>
> `![Bifocal UI](docs/screenshot.png)`

## Quick start (Docker Compose)

Prerequisites: Docker Engine / Docker Desktop with Compose v2 (`docker compose`).

```bash
# 1. Create your local config from the template (required; compose fails without .env)
cp .env.example .env
# Windows PowerShell: Copy-Item .env.example .env

# 2. Edit .env and set at least LLM_API_KEY; optionally change the base URL and model

# 3. Build and start
docker compose up -d --build
```

Open <http://127.0.0.1:8000>.

- The service binds only to `127.0.0.1:8000`; it is not exposed to your LAN or the internet.
- The database and uploads live in `./data` (mounted at `/app/data`); removing the container does not lose data. Back up this directory.
- Stop with `docker compose down`; after code or dependency changes run `docker compose up -d --build` again.
- The image ships Pango and CJK fonts, so PDF export (including Chinese) works inside the container.

## Local development

Requires Python 3.11+ and Node.js 20+.

### Backend

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -e ".[dev]"
uvicorn app.main:app --reload
```

The backend runs at <http://127.0.0.1:8000>; API docs are at <http://127.0.0.1:8000/docs>.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The dev server runs at <http://127.0.0.1:5173> and proxies `/api` to `127.0.0.1:8000`, so the backend must be running too.

For a production build run `npm run build`; the output is `frontend/dist`. When that directory exists, the backend serves it automatically (direct reloads of `/sessions/<id>` and `/settings` work). The Docker image does this out of the box.

> PDF export depends on the system Pango library. Some Windows environments lack it; PDF export then returns unavailable — use the print-friendly HTML page or the Docker image instead.

## Configure your own LLM

This tool ships no model key. You provide an OpenAI Chat Completions-compatible endpoint: Base URL, API key, and model name.

Two ways to configure it (the in-app setting wins over environment variables):

- The in-app "Model settings" page, stored in the local database;
- Or copy `.env.example` to `.env` and fill in:

```dotenv
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=your-key
LLM_MODEL=deepseek-chat
```

Common providers:

| Provider | LLM_BASE_URL | Example LLM_MODEL |
| --- | --- | --- |
| DeepSeek | `https://api.deepseek.com` | `deepseek-chat` |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| Ollama (local) | `http://127.0.0.1:11434/v1` | `qwen2.5:7b` |

Ollama does not validate the key; any non-empty value works. If you run Docker and Ollama on the host, the base URL is usually `http://host.docker.internal:11434/v1` (Docker Desktop). The settings page has a "Test connection" button. Use a model that reliably emits JSON.

## Privacy

- Single user, no accounts, no login; listens on `127.0.0.1` by default — do not expose it to the public internet.
- Data lives in local SQLite (`data/bifocal.db`); uploaded resumes are in `data/uploads/`; exports are generated locally too.
- Your resume, JD, and extra context are sent **only** to the LLM endpoint you configure. With a cloud provider such as DeepSeek/OpenAI, that content leaves your machine under that provider's terms; with local Ollama it does not.
- No telemetry, no analytics, no usage reporting, no vendor API key, and no data sent to any other third party.

## Supported formats and limits

- `.pdf` (text layer required), `.docx`, `.txt`; maximum 10 MB per file.
- Scanned or image-only PDFs cannot be parsed (this project does **not** do OCR).
- Legacy `.doc`, `.rtf`, images, and similar formats are not supported; convert or paste text first.
- Built for single-user local use; there is no multi-tenancy, permissions, or login system.

## Fact-check guarantee

Numbers, companies, titles, and technologies in the rewrite are checked item by item:

- The rewrite cannot invent facts that are absent from the original resume and untraceable to supplements you confirmed.
- Statements that cannot be verified or exceed their evidence are flagged in the fact check and need your confirmation.
- Only supplements you marked as actually true enter the rewrite.
- If the fact check is missing or unacknowledged, the server blocks export.

It cannot guarantee that everything is "absolutely true", but it does guarantee that the exported version went through a fact-check flow you confirmed, rather than free-form model invention.

## Project boundary

This project covers only candidate-side basic matching and rewriting. It does not include recruiter-side deep intelligence or structured multi-dimensional assessment. See [docs/BOUNDARY.md](docs/BOUNDARY.md).

## Examples

`examples/` contains a fictional Chinese backend-engineer resume and a JD with must-haves, nice-to-haves, and hard constraints. Use them to try the app or for testing:

- [examples/sample-resume.txt](examples/sample-resume.txt)
- [examples/sample-jd.txt](examples/sample-jd.txt)

All people, companies, contact details, and projects in the examples are fictional and for demonstration only.

## License

MIT. See [LICENSE](LICENSE).

## Contact

This repository is free and open source. If you need a more professional resume optimization service (in-depth human review, job-search strategy consulting), feel free to contact the author:

- WeChat: `Abram_Star` (please mention "resume optimization" when adding)

Issues and suggestions are welcome on GitHub. If this project helps you, a Star ⭐ is appreciated.
