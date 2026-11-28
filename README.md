# AWAAZ

*Understand. Express. Live Independently — a multilingual, voice-first AI accessibility companion for elderly users and people with speech, hearing, visual, or digital-literacy barriers.*

Built for **Hackathon Submission** — Multilingual Voice-First AI Accessibility Platform (`UNDERSTAND` vertical slice).

**🔗 Local / Docker app:** `http://localhost:3000` (starts with `docker compose up --build`, no API keys or `.env` required). Click through **Home Dashboard** → **My Documents** → **Understand Workspace**.

---

## For reviewers — start here

*Fastest path, 2 minutes, one command (`docker compose up --build`).* Open `http://localhost:3000` and click through:

1. **Home Dashboard (`http://localhost:3000`)** — Shows the voice-first accessibility studio, a Before/After speech-cleanup preview (raw spoken Hindi/Hinglish → cleaned question → cited page answer), active engine status (live or labelled local fallback when no key is set), and pre-seeded hospital documents.
2. **My Documents (`http://localhost:3000/documents`)** — Upload PDFs, scanned PDFs, JPG/PNG photos, or pasted text. Deliberately validates magic bytes, enforces per-user isolation, detects SHA-256 duplicates, surfaces OCR confidence warnings, and lets users inspect extracted pages or reprocess.
3. **Understand Workspace (`http://localhost:3000/understand`)** — Core interactive screen: tap the large microphone button (or type text) in **English**, **हिन्दी**, or **Hinglish**, verify critical numbers/dates before sending, hear explanations aloud with speed/pause/replay controls, and expand verified source citations.
4. **API & Agent Trace Inspection (`http://localhost:8000/docs` & collapsible trace panel)** — Inspects every LangGraph step, validated tool call (`retrieve_document_context`, `inspect_document_page`, `search_verified_knowledge`, `request_clarification`, `generate_accessible_response`), token usage, and grounding status.

*Try asking a question or uploading a note:* Select **CityCare Hospital Discharge Summary**, click **Explain This Document**, and ask *"Mujhe Metformin dawai kab leni hai aur follow up kab hai?"* (or click a quick prompt). Every turn is persisted in SQLite/PostgreSQL and retrieves fresh document chunks with verified page citations.

*How to tell this isn't a mockup:* Running `docker compose up --build` (or local `alembic upgrade head && python -m scripts.seed`) executes real database migrations, PyMuPDF + RapidOCR extraction, structure-aware chunking, hybrid vector + keyword retrieval, bounded LangGraph orchestration, and deterministic grounding validation—with zero hardcoded answers or fake API keys.

## Key deliverables / Gate items

| # | Item | Where |
| --- | --- | --- |
| 1 | Architecture document | [ARCHITECTURE.md](ARCHITECTURE.md) |
| 2 | Agent rules | [AGENTS.md](AGENTS.md) |
| 3 | Working code | [docker-compose.yml](docker-compose.yml) or run locally below |
| 4 | Custom agent + skill | [AGENTS_AND_SKILLS.md](AGENTS_AND_SKILLS.md) |
| 5 | Green CI/CD pipeline | [Actions tab](../../actions) ([ci.yml](.github/workflows/ci.yml)) |

## Run it yourself (~2 minutes, no API key needed)

### Option A: One-command Docker Compose (PostgreSQL + pgvector + Backend + Frontend)

```bash
git clone https://github.com/7tanmay7/AWAAJ.git
cd AWAAJ
docker compose up --build
```
Open **`http://localhost:3000`** (Frontend) and **`http://localhost:8000/docs`** (Backend API). No `.env` file or paid API keys are required—when no keys are set, AWAAZ automatically runs with `local_multilingual` embeddings, `rapidocr-onnxruntime` OCR, and explicitly labelled offline fallbacks for LLM/STT/TTS.

### Option B: Run Locally Without Docker

```bash
git clone https://github.com/7tanmay7/AWAAJ.git
cd AWAAJ

# 1. Backend (migrations, seed sample hospital docs, tests, server on :8000)
cd backend
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1 | Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
python -m scripts.seed
pytest -v
uvicorn app.main:app --host 127.0.0.1 --port 8000

# 2. Frontend (in a second terminal, runs on :3000)
cd frontend
npm install && npm run build && npm run start   # http://localhost:3000
```

## Optional API Keys (`.env.example`)

Copy `.env.example` to `.env` only if you want to enable live cloud providers (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `DEEPGRAM_API_KEY`, `ELEVENLABS_API_KEY`). AWAAZ starts and runs its full workflow without any `.env` file.

## Deploying on Vercel

- **Frontend (Next.js)**: In Vercel Project Settings, set **Root Directory** to `frontend` and set `NEXT_PUBLIC_API_BASE_URL` to your deployed backend URL (e.g., `https://your-backend.vercel.app/api/v1`).
- **Backend (FastAPI)**: Heavy local OCR binaries (`rapidocr-onnxruntime`, `opencv`, `onnxruntime`, `numpy`) are isolated in the `[ocr]` optional extra so the base `backend/pyproject.toml` stays well under Vercel's 500 MB Lambda limit, while `backend/Dockerfile` installs `.[ocr]` for full local/Docker OCR. Set **Root Directory** to `backend` if deploying the API as its own Vercel Python project (or deploy `backend/Dockerfile` on Render/Railway/Cloud Run).

