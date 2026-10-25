# Reviewlab — AI Code Reviewer

Reviewlab is a self-hosted, privacy-first code review platform and quality dashboard. It pairs deterministic static analysis tools (**Ruff**, **Bandit**, and **Semgrep**) with LLM intelligence (**Ollama** or any OpenAI-compatible provider) to evaluate code quality, detect security vulnerabilities, compute maintainability metrics, and provide interactive AI review recommendations.

---

## Features

- **Multi-Tool Static Analysis**:
  - **Ruff**: High-performance Python linting and code formatting checks.
  - **Bandit**: Security vulnerability detection for Python.
  - **Semgrep**: AST-based static analysis with custom rules for Python, JavaScript, and TypeScript.
- **Code Quality Scorecard & Metrics**:
  - Computes cyclomatic complexity, Halstead metrics, maintainability index, and an overall Quality Score (0–100).
  - Historical delta tracking (compare current score vs. previous review).
- **AI-Powered Code Review**:
  - Generates actionable review summaries, identifies subtle edge cases and logic bugs, highlights code strengths, and suggests concrete improvements.
- **Interactive Review Chat**:
  - Ask follow-up questions directly on any past or present review (e.g. *"How can I refactor lines 30-45 to avoid the Bandit warning?"*).
- **GitHub & Pull Request Reviews**:
  - Import repositories and inspect files directly from GitHub.
  - Snapshot review for GitHub Pull Requests.
- **CI/CD Automation CLI**:
  - Headless runner (`backend/cli.py`) for CI workflows with exit code triggers (e.g., `--fail-on-high`).
- **Privacy-First & Local**:
  - Fully functional offline using local Ollama models (`qwen3:8b`) and local SQLite/PostgreSQL.

---

## Tech Stack

- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, Uvicorn
- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS v4, Lucide Icons
- **Static Analysis**: Ruff, Bandit, Semgrep
- **Database**: SQLite (default) or PostgreSQL (via psycopg)
- **Deployment**: Docker, Docker Compose, Nginx

---

## Quick Start

### Option 1: Docker Compose (Recommended)

Run the full stack (database, backend, frontend) with one command:

```bash
docker compose up --build
```

- Open the web interface at: `http://localhost:8080`
- The backend API runs at: `http://localhost:8001`

*(Note: Docker configuration forwards AI requests to `host.docker.internal:11434` for local Ollama).*

---

### Option 2: Local Development

#### 1. Configure Environment
Copy the example environment file:
```bash
cp .env.example .env
# Or on Windows PowerShell:
Copy-Item .env.example .env
```

Edit `.env` to configure your AI provider (e.g., Ollama or OpenAI) and database.

#### 2. Start Ollama (Optional for AI features)
If using local Ollama:
```bash
ollama pull qwen3:8b
ollama serve
```

#### 3. Backend Setup
```bash
# Create virtual environment
python -m venv backend/.venv

# Activate virtual environment
# Windows PowerShell:
.\backend\.venv\Scripts\Activate.ps1
# macOS/Linux:
source backend/.venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt
# Optional: install semgrep for AST analysis
pip install -r backend/requirements-semgrep.txt

# Run the backend server
uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
```

#### 4. Frontend Setup
In a new terminal:
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5174` in your browser.

---

## Automation CLI (CI/CD)

Reviewlab includes a standalone CLI tool for automated pull request reviews:

```bash
python -m backend.cli --repository "owner/repo" --pr 42 --fail-on-high --output "report.json"
```

Exit codes:
- `0`: Review passed without blocking issues.
- `1`: High or critical severity findings detected (`--fail-on-high`).
- `2`: Analysis could not be completed or no valid files were reviewed.

---

## Testing

Run the automated test suites:

### Backend Tests (pytest)
```bash
pytest
```

### Frontend Tests & Linting
```bash
cd frontend
npm test
npm run format:check
npm run build
```

---

## Project Structure

```text
├── backend/
│   ├── rules/                # Semgrep security rules
│   ├── services/             # Static analyzer, AI client, metrics engine, GitHub client
│   ├── cli.py                # Standalone CI/CD automation runner
│   ├── config.py             # App settings and environment variables
│   ├── database.py           # SQLAlchemy database configuration
│   ├── main.py               # FastAPI application and route endpoints
│   ├── repository.py         # Data access layer for review persistence
│   └── schemas.py            # Pydantic request and response models
├── frontend/
│   ├── src/
│   │   ├── components/       # Code editor, review panel, GitHub panel, history drawer
│   │   ├── api.ts            # Typed HTTP client for the backend API
│   │   ├── App.tsx           # Main application layout and state management
│   │   └── lib.ts            # Scoring helpers and syntax detection
│   └── package.json
├── test/                     # Pytest suite & frontend unit tests
├── compose.yaml              # Docker Compose multi-service deployment
├── run.ps1                   # Windows helper script
└── run.sh                    # Unix helper script
```
