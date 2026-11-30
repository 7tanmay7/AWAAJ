# AWAAZ

<div align="center">

# AWAAZ
### Understand. Express. Live Independently.

**A multilingual, voice-first AI accessibility companion designed to help elderly users and people facing speech, hearing, visual, language, or digital-literacy barriers understand important information independently.**

Built for **Scaler Hackathon** — Multilingual Voice-First AI Accessibility Platform.

**Current submission: UNDERSTAND vertical slice**

[GitHub Repository](https://github.com/7tanmay7/AWAAJ) •
[Architecture](ARCHITECTURE.md) •
[Agents & Skills](AGENTS_AND_SKILLS.md) •
[CI Pipeline](.github/workflows/ci.yml)

</div>

---

## Product Demo

**YouTube Demo:** Add the final Public or Unlisted video link here.

<!-- Replace the placeholder below with the actual YouTube URL -->
[Watch the AWAAZ Product Demo](PASTE_YOUTUBE_URL_HERE)

The current hackathon build focuses on **UNDERSTAND**. EXPRESS and NAVIGATE are future extension areas, not part of the current end-to-end demo.

---

## The Problem AWAAZ Addresses

Important information is often buried in hospital papers, bills, notices, prescriptions, and other everyday documents.

Dense wording, language barriers, small text, and limited digital literacy can make these documents difficult to understand and use independently.

For elderly individuals and people with accessibility barriers, understanding a simple instruction or finding an important date can become an unnecessary challenge.

**AWAAZ aims to make this information easier to access, understand, and verify.**

## Our Solution

AWAAZ lets a user select a document, ask a question in **English, हिन्दी, or Hinglish**, and receive a simpler explanation with references to the source pages.

Instead of requiring users to understand complicated document language, AWAAZ turns document information into a more accessible conversation.

The experience combines:

- Document-based question answering.
- Simple, structured explanations.
- Page-level source citations.
- Voice and text interaction.
- Audio playback of explanations.
- Multilingual interaction.
- Safety-oriented handling when information is missing or unclear.

---

## Product Walkthrough

### 1. Understand Workspace

The workspace brings document selection and voice/text question entry into one place.

Users can select a completed document and ask questions about its contents using the microphone or text input.

![AWAAZ Understand Workspace showing an active hospital discharge summary, voice-first input panel, and text question option](docs/images/understand-workspace.jpg)

### 2. Simple Answers, Playback, and Citations

Answers are presented as readable points with practical next steps, audio playback controls, and expandable source citations.

Users can verify the information against the original document pages.

The interface also makes clear when browser voice synthesis is being used as a fallback.

![AWAAZ answer view showing a document-grounded explanation, next steps, listen and replay controls, and source citations](docs/images/answer-citations-audio.jpg)

---

## What the Current Build Includes

| Feature | Description |
|---|---|
| Document Intake | Supports PDFs, scanned PDFs, JPG/PNG images, and pasted text. |
| Document Extraction | Uses PyMuPDF for digital PDFs, with OCR support through RapidOCR and/or Tesseract when available. |
| Multilingual Interaction | Supports English, Hindi (Devanagari), and Romanized Hinglish question paths. |
| Voice and Text Interface | Provides microphone-based input and text entry, with configurable speech adapters and explicitly labelled fallback behaviour. |
| Hybrid Retrieval | Combines semantic/vector retrieval with keyword ranking and reranking. |
| Grounded Explanations | Produces simple summaries, numbered points, practical next steps, and page-level citations. |
| Audio Playback | Provides listen, pause, replay, and speed controls in the Understand workspace. |
| Safety-Oriented Handling | Supports clarification for ambiguous input, checks critical numeric details, and insufficient-evidence responses instead of unsupported guesses. |
| Traceability | Allows inspection of the bounded agent/tool execution trace for a conversation. |
| Accessibility | Provides a mobile-first interface with accessibility-oriented controls and readable layouts. |

---

## How AWAAZ Works

The current workflow takes information from a document and turns it into a simpler, evidence-grounded explanation.

![AWAAZ workflow from document intake to a grounded explanation with citations and audio](docs/images/awaaz-product-flow.svg)

### Step-by-step workflow

1. **Document Input** — The user uploads a PDF, scanned document, image, or pastes text.
2. **Extraction** — The system extracts document text using PyMuPDF or available OCR engines.
3. **Cleaning and Chunking** — Text is cleaned and divided into page-aware chunks while preserving important details.
4. **Evidence Retrieval** — Hybrid retrieval finds relevant document sections for each question.
5. **Agent Orchestration** — A bounded LangGraph workflow manages intent detection, retrieval, evidence evaluation, and response generation.
6. **Grounded Answer** — The response is structured into simple explanations, numbered points, and practical next steps.
7. **Verification and Accessibility** — Page citations and audio playback help users access and verify the explanation.

---

## Reviewer Quick Start

The fastest way to explore the project is through Docker Compose.

### Option A: One-command Docker Compose

**Prerequisites:** Docker Desktop or Docker Engine with Docker Compose.

```bash
git clone https://github.com/7tanmay7/AWAAJ.git

cd AWAAJ

docker compose up --build
```

Open the following URLs:

| Service | URL |
|---|---|
| Frontend | [http://localhost:3000](http://localhost:3000) |
| Backend API Docs | [http://localhost:8000/docs](http://localhost:8000/docs) |

The local setup is designed to start without paid API keys or a custom `.env` file.

When cloud credentials are absent, AWAAZ uses the configured local embedding/OCR paths and explicitly labelled fallback providers for LLM, STT, or TTS where applicable.

### Reviewer Navigation Path

Follow this path in the app:

1. **Home Dashboard** (`http://localhost:3000`)  
   Review the accessibility studio, engine/fallback status, speech-cleanup preview, and sample documents.

2. **My Documents** (`http://localhost:3000/documents`)  
   Upload a PDF, scanned document, image, or pasted text. Inspect extraction status and pages.

3. **Understand Workspace** (`http://localhost:3000/understand`)  
   Select a completed document and ask a question by voice or text in English, Hindi, or Hinglish.

4. **Answer View**  
   Review the explanation, next steps, audio controls, and source citations.

5. **API and Agent Trace Inspection**  
   Open the FastAPI documentation or the collapsible trace panel in the workspace.

### Example Question

Select **CityCare Hospital Discharge Summary** and click **Explain This Document**.

Ask:

> Mujhe Metformin dawai kab leni hai aur follow up kab hai?

Review the returned answer and verify the cited page references in the source document.

The repository includes synthetic hospital sample documents for repeatable reviewer testing. These are demo data, not real patient records or medical advice.

---

## How to Tell This Isn't Just a Mockup

Running `docker compose up --build` or following the local setup executes the application workflow using its configured services.

The codebase includes:

- Real database migrations through Alembic.
- PDF extraction using PyMuPDF.
- OCR support through RapidOCR and/or Tesseract, depending on availability.
- Structure-aware, page-bound document chunking.
- Hybrid vector and keyword retrieval.
- Bounded LangGraph orchestration.
- Validated tool calls.
- Grounding and citation validation.
- Conversation and document persistence.

The local fallback configuration is explicitly labelled where applicable. It should not be confused with a live cloud LLM, STT, or TTS provider.

---

## Technical Architecture

AWAAZ follows a modular frontend/backend architecture.

![AWAAZ architecture showing the Next.js frontend, FastAPI API, LangGraph workflow, document pipeline, retrieval storage, and voice adapters](docs/images/awaaz-architecture.svg)

### Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js App Router, React, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic |
| Agent Orchestration | LangGraph, LangChain Core, validated tool registry |
| Document Processing | PyMuPDF, RapidOCR / Tesseract OCR, text cleaning, page-aware chunking |
| Retrieval | Embeddings, keyword search, reranking, Reciprocal Rank Fusion |
| Database | PostgreSQL + pgvector; SQLite fallback for local development and CI |
| Persistence | SQLAlchemy async ORM and Alembic migrations |
| Voice | Configurable STT/TTS adapters with explicit fallback behaviour |
| Deployment | Docker Compose, Vercel frontend, container-based backend deployment |

For deeper implementation details, see [ARCHITECTURE.md](ARCHITECTURE.md).

---

## Document Intelligence and RAG Pipeline

### Document Validation

- Magic-byte validation for supported file types.
- Upload size limits.
- Filename sanitization.
- SHA-256 duplicate detection.
- Per-user document isolation.

### Extraction

- Digital PDFs through PyMuPDF.
- Scanned PDFs and JPG/PNG through available OCR engines.
- OCR confidence warnings where applicable.
- Extracted page text and metadata.

### Cleaning and Chunking

- Preserves important numbers, dates, dosages, and currency amounts.
- Cleans common extraction artefacts.
- Splits content along document structure and page boundaries.
- Maintains page references for source citations.

### Hybrid Retrieval

- Semantic/vector similarity.
- Keyword-based retrieval.
- Reciprocal Rank Fusion.
- Reranking using relevant document entities.

The system retrieves relevant document context for each factual question.

---

## Custom Agent and Tool Architecture

AWAAZ uses a bounded LangGraph workflow with a validated tool registry.

The agent workflow includes:

1. `detect_intent_and_language`
2. `check_document_status`
3. `retrieve_evidence`
4. `evaluate_sufficiency`
5. `inspect_and_lookup`
6. `synthesize`
7. `validate_grounding`

### Dedicated AWAAZ Tools

| Tool | Purpose |
|---|---|
| `retrieve_document_context` | Retrieves relevant chunks from the active user's selected document. |
| `inspect_document_page` | Inspects extracted page text and OCR metadata for a specific page. |
| `search_verified_knowledge` | Looks up curated reference information when applicable. |
| `request_clarification` | Requests clarification for ambiguous or uncertain questions. |
| `generate_accessible_response` | Produces the structured accessible response payload. |

### Safety Guardrails

- Strict Pydantic argument validation.
- Document ownership checks.
- Bounded tool calls and timeouts.
- Duplicate-call suppression.
- Citation ownership and page-bound checks.
- Validation of critical numeric claims against retrieved evidence.
- Insufficient-evidence responses when the available context is not sufficient.

For more information, see [AGENTS_AND_SKILLS.md](AGENTS_AND_SKILLS.md).

---

## Accessibility and Language Support

AWAAZ is designed around accessibility rather than treating it as an additional feature.

The current implementation focuses on:

- English, हिन्दी, and Romanized Hinglish interaction paths.
- Voice and text question entry.
- Readable explanations and numbered instructions.
- Audio playback with pause, replay, and speed controls.
- Page-level citations for verification.
- Accessibility-oriented controls and mobile-first layouts.
- Clarification when input is ambiguous.

The long-term vision is to make important information independently accessible to people with different communication and digital-literacy needs.

---

## Run Locally Without Docker

Use two terminals.

### Terminal 1 — Backend

```bash
git clone https://github.com/7tanmay7/AWAAJ.git

cd AWAAJ/backend

python -m venv .venv
```

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
source .venv/bin/activate
```

Install dependencies and run migrations:

```bash
pip install -e ".[dev]"

alembic upgrade head

python -m scripts.seed

pytest -v

uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Terminal 2 — Frontend

Open a second terminal from the repository root:

```bash
cd AWAAJ/frontend

npm install

npm run build

npm run start
```

Open:

[http://localhost:3000](http://localhost:3000)

---

## Optional API Keys

The local setup is designed to start without paid API keys.

To enable supported cloud providers, copy `.env.example` to `.env` and add the relevant credentials.

Examples:

```env
GEMINI_API_KEY=
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
DEEPGRAM_API_KEY=
ELEVENLABS_API_KEY=
```

Never commit real API keys, passwords, or secrets to the repository.

---

## Deployment Notes

### Frontend — Vercel

- Set the project Root Directory to `frontend`.
- Configure `NEXT_PUBLIC_API_BASE_URL` to point to the deployed backend's `/api/v1` base URL.
- Ensure the frontend origin is allowed by backend CORS configuration.

### Backend — FastAPI

For the full OCR dependency set, use `backend/Dockerfile` on a container host such as:

- Render
- Railway
- Google Cloud Run

A serverless deployment may require a reduced OCR and storage configuration because OCR dependencies and local file persistence have different runtime constraints.

---

## Privacy and Responsible Use

AWAAZ is intended to help users understand what a selected document says. It is not a replacement for a qualified professional, official authority, or medical advice.

The project incorporates:

- Per-user document and conversation scoping.
- Evidence-based responses.
- Page-level citations.
- Clarification for ambiguous input.
- Insufficient-evidence handling.
- Synthetic demo documents for repeatable testing.

Users should verify critical information against the original document and consult the relevant professional or authority when needed.

---

## Repository Guide

| File / Folder | Purpose |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Architecture and engineering decisions |
| [AGENTS.md](AGENTS.md) | Repository agent instructions |
| [AGENTS_AND_SKILLS.md](AGENTS_AND_SKILLS.md) | Custom agent tools, capabilities, and guardrails |
| [docker-compose.yml](docker-compose.yml) | Local multi-service setup |
| `backend/` | FastAPI API, ingestion, retrieval, agents, and voice adapters |
| `frontend/` | Next.js application |
| `docs/synthetic_samples/` | Synthetic reviewer documents |
| `docs/images/` | Product screenshots and project diagrams |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | CI workflow definition |

---

## Hackathon Deliverables

| # | Deliverable | Link |
|---|---|---|
| 1 | Architecture Document | [ARCHITECTURE.md](ARCHITECTURE.md) |
| 2 | Agent Rules | [AGENTS.md](AGENTS.md) |
| 3 | Working Code | [Docker Compose](docker-compose.yml) |
| 4 | Custom Agent and Skills | [AGENTS_AND_SKILLS.md](AGENTS_AND_SKILLS.md) |
| 5 | CI/CD Pipeline | [GitHub Actions](../../actions) |
| 6 | Product Demonstration | Add Public or Unlisted YouTube URL above |

---

<div align="center">

## AWAAZ

### Understand. Express. Live Independently.

**Scaler Hackathon · UNDERSTAND Vertical Slice**

Making important information easier to understand, one document at a time.

</div>
