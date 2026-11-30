<div align="center">
  <h1>AWAAZ</h1>
  <h3>Understand. Express. Live Independently.</h3>
  <p><strong>A multilingual, voice-first AI accessibility companion that helps people understand important documents in simple language.</strong></p>
  <p>Built for the <strong>Scaler Hackathon</strong> · Current submission: <code>UNDERSTAND</code> vertical slice</p>
  <p>
    <a href="https://github.com/7tanmay7/AWAAJ">Repository</a> ·
    <a href="ARCHITECTURE.md">Architecture</a> ·
    <a href="AGENTS_AND_SKILLS.md">Agents &amp; Tools</a> ·
    <a href="https://github.com/7tanmay7/AWAAJ/actions">CI workflow</a>
  </p>
</div>Product demo
YouTube: Add the final Public or Unlisted video link here.
The current hackathon build focuses on UNDERSTAND. EXPRESS and NAVIGATE are future extension areas, not part of the current end-to-end demo.

The problem AWAAZ addresses
Important information is often buried in hospital papers, bills, notices, and other documents. Dense wording, language barriers, and small text can make those documents difficult to use independently.

AWAAZ lets a user select a document, ask a question in English, हिन्दी, or Hinglish, and receive a simpler explanation with references to the source pages.
Product walkthrough
Understand Workspace
The workspace brings document selection and voice/text question entry into one place.
<p align="center">
  <img src="docs/images/understand-workspace.jpg" alt="AWAAZ Understand Workspace showing an active hospital discharge summary, voice-first input panel, and text question option" width="100%" />
</p>Simple answers, playback, and citations
Answers are presented as readable points with next steps, audio playback controls, and expandable source citations. The interface also makes clear when browser voice synthesis is being used as a fallback.
<p align="center">
  <img src="docs/images/answer-citations-audio.jpg" alt="AWAAZ answer view showing a document-grounded explanation, next step, listen and replay controls, and source citations" width="100%" />
</p>What the current build includes
- Document intake: PDF, scanned PDF, JPG/PNG images, and pasted text.
- Document extraction: PyMuPDF for digital PDFs, with OCR support through RapidOCR and/or Tesseract when available.
- Multilingual interaction: English, Hindi (Devanagari), and Romanized Hinglish question paths.
- Voice and text interface: microphone-based input and text entry, with provider-backed speech adapters and explicitly labelled fallback behaviour.
- Hybrid retrieval: semantic/vector retrieval combined with keyword ranking and reranking.
- Grounded explanations: simple summaries, numbered points, practical next steps, and page-level citations.
- Audio playback: listen, pause, replay, and speed controls in the Understand workspace.
- Safety-oriented handling: clarification for ambiguous input, checks on critical numeric details, and insufficient-evidence responses instead of unsupported guesses.
- Traceability: inspect the bounded agent/tool execution trace for a conversation.
Reviewer quick start
The fastest way to explore the project is with Docker Compose.
git clone https://github.com/7tanmay7/AWAAJ.git
cd AWAAJ
docker compose up --build
Then open:
Service	URL
Frontend	http://localhost:3000
Backend API docs	http://localhost:8000/docs


Follow this path in the app:
1. Home Dashboard — review the accessibility studio, engine/fallback status, and sample documents.
2. My Documents — upload a PDF, scan, image, or pasted text; inspect extraction status and pages.
3. Understand Workspace — select a completed document and ask a question by voice or text in English, Hindi, or Hinglish.
4. Answer view — review the explanation, next step, audio controls, and source citations.
5. API and trace inspection — open the FastAPI docs or the workspace trace panel.
The repository includes synthetic hospital sample documents for repeatable testing. They are demo data, not real patient records or medical advice.
Example question
Select CityCare Hospital Discharge Summary, choose Explain This Document, and ask:
Mujhe Metformin dawai kab leni hai aur follow up kab hai?

Review the returned answer and verify the cited page references in the source document.
How it works
<img src="docs/images/awaaz-product-flow.svg" alt="AWAAZ workflow from document intake to a grounded explanation with citations and audio" width="100%" />For deeper implementation details, see [ARCHITECTURE.md](ARCHITECTURE.md) and [AGENTS_AND_SKILLS.md](AGENTS_AND_SKILLS.md).
Architecture
<img src="docs/images/awaaz-architecture.svg" alt="AWAAZ architecture showing the Next.js frontend, FastAPI API, LangGraph workflow, document pipeline, retrieval storage, and voice adapters" width="100%" />Technology
Layer	Technologies
Frontend	Next.js App Router, React, TypeScript, Tailwind CSS
Backend	Python, FastAPI, Pydantic
Agent orchestration	LangGraph, LangChain Core, validated tool registry
Document processing	PyMuPDF, RapidOCR / Tesseract OCR, text cleaning, page-aware chunking
Retrieval	Embeddings, keyword search, reranking, reciprocal-rank fusion
Database	PostgreSQL + pgvector; SQLite fallback for local development and CI
Persistence	SQLAlchemy async ORM and Alembic migrations
Voice	Configurable STT/TTS adapters with explicit fallback behaviour


Run locally without Docker
Use two terminals.

Terminal 1 — backend
cd AWAAJ/backend
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# macOS / Linux
# source .venv/bin/activate

pip install -e ".[dev]"
alembic upgrade head
python -m scripts.seed
pytest -v
uvicorn app.main:app --host 127.0.0.1 --port 8000
Terminal 2 — frontend
cd AWAAJ/frontend
npm install
npm run build
npm run start
Open http://localhost:3000.
Optional API keys
The local setup is designed to start without paid API keys. In that configuration, the app uses the local embedding/OCR paths and explicitly labelled fallback providers where configured. To enable supported cloud providers, copy .env.example to .env and add the relevant credentials, for example:
- GEMINI_API_KEY
- OPENAI_API_KEY
- ANTHROPIC_API_KEY
- DEEPGRAM_API_KEY
- ELEVENLABS_API_KEY
Never commit real API keys or secrets.
Deployment notes
- Frontend: For Vercel, set the project root directory to frontend and configure NEXT_PUBLIC_API_BASE_URL to the deployed backend's /api/v1 base URL.
- Backend: For the full OCR dependency set, use backend/Dockerfile on a container host such as Render, Railway, or Cloud Run. A serverless deployment may require a reduced OCR/storage configuration.
Repository guide
Path	Purpose
[ARCHITECTURE.md](ARCHITECTURE.md)	Architecture and engineering decisions
[AGENTS.md](AGENTS.md)	Repository agent instructions
[AGENTS_AND_SKILLS.md](AGENTS_AND_SKILLS.md)	Custom agent tools, capabilities, and guardrails
[docker-compose.yml](docker-compose.yml)	Local multi-service setup
[](backend/)	FastAPI API, ingestion, retrieval, agents, and voice adapters
[](frontend/)	Next.js application
[](docs/synthetic_samples/)	Synthetic reviewer documents
[](docs/images/)	Product screenshots and project diagrams
[ci.yml](.github/workflows/ci.yml)	CI workflow definition


Hackathon deliverables
1. [Architecture document](ARCHITECTURE.md)
2. [Agent rules](AGENTS.md)
3. [Working code and Docker Compose setup](docker-compose.yml)
4. [Custom agent and tools documentation](AGENTS_AND_SKILLS.md)
5. [CI workflow](.github/workflows/ci.yml)
<div align="center">
  <strong>AWAAZ — Understand. Express. Live Independently.</strong>
  <br />
  <sub>Scaler Hackathon · UNDERSTAND vertical slice</sub>
</div>
