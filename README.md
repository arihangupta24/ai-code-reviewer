# Reviewlab — AI Code Reviewer

**A full-stack code reviewer combining static analysis with optional AI explanations, code suggestions, GitHub imports, and persistent review history. Built with React, TypeScript, FastAPI, and SQLAlchemy, with PostgreSQL available through Docker Compose.**

This project is a local, single-user application. Python receives Ruff and Bandit checks; the optional Semgrep runner supplies a small set of Python/JavaScript/TypeScript security rules. AI features require a running Ollama model or a configured compatible API.

![Reviewlab workspace](preview.jpg)

## Implemented and planned

| Feature | Current implementation |
| --- | --- |
| Paste and upload code | Editable source, UTF-8 uploads, filename validation, 100 KB / 60,000-character limits. Supports `.py`, `.js`, `.jsx`, `.ts`, `.tsx`. |
| Static analysis | Real Ruff and Bandit subprocesses; Semgrep adapter and four local security rules. Tool availability and failures are visible in each report. Submitted code is never executed. |
| AI review | Ollama and OpenAI-compatible HTTP adapters, validated structured output, issue explanations, performance suggestions, and optional rewritten code. Static findings survive provider failure. |
| Code comparison | Original and suggested code, line differences, and download. Ruff safe fixes work without AI. Suggested changes are not automatically applied or functionally tested. |
| Quality signals | Severity-weighted heuristic score, line/function counts, and a Python branch-count complexity approximation. No fabricated score when no analyzer completes. |
| Review history | Database-backed reports, pagination, search, same-file score trends, and saved review-specific assistant conversations. |
| GitHub files | Read-only public repository browsing, commit-pinned selection, and individual file reviews. Private repositories require a backend token. |
| Pull requests | Reviews full head-version snapshots of selected changed source files, including fork PRs. The UI reviews up to 3 files; API/CLI allow up to 5, selected from the first 100 changed files. Skipped/limited coverage is reported. |
| Automation | CLI with JSON reports and severity exit codes. An optional GitHub Actions template is supplied under `test/`; it is not activated automatically. |
| Deployment configuration | Dockerfiles, Nginx, and a PostgreSQL Compose service. Local development defaults to SQLite. |

**Planned, not implemented:** GitHub OAuth/App installation, webhook-triggered reviews, inline PR comments, diff-aware analysis, repository-wide reasoning/RAG, authentication and team permissions, database migrations, background jobs, automatic test generation, IDE integration, and hosted cloud deployment.

Performance and logical-error suggestions are model-dependent, not guaranteed detections. Scores are not a maintainability index or proof of security. Halstead metrics are not implemented.

## Structure

Exactly three top-level source directories; configuration and documentation remain root files:

```text
ai-code-reviewer/
├── backend/
│   ├── services/       # Analysis, AI, assistant, GitHub orchestration
│   ├── rules/          # Local Semgrep rules
│   ├── main.py         # FastAPI routes and dependency setup
│   ├── schemas.py      # Typed requests, findings, reports
│   ├── config.py       # Environment settings
│   ├── database.py     # SQLAlchemy engine and tables
│   ├── repository.py   # Review and conversation persistence
│   └── cli.py          # Terminal/CI PR reviewer
├── frontend/
│   └── src/
│       ├── components/ # Editor, findings, comparison, chat, history, GitHub
│       ├── App.tsx     # Workspace state and layout
│       ├── api.ts      # Typed HTTP requests
│       ├── lib.ts      # Small presentation helpers and sample
│       └── styles.css # Responsive interface and Tailwind entry
├── test/               # Pytest, frontend helper tests, optional CI template
├── compose.yaml
├── .env.example
├── run.ps1
└── run.sh
```

## Quick start

Use Python 3.12 and Node.js 24. Run setup commands from the project root. No AI service is required to try Python static analysis.

### Windows PowerShell

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r test/requirements.txt
Copy-Item .env.example .env
cd frontend
npm ci
cd ..
```

For a first static-only run, set `AI_PROVIDER=disabled` in `.env`. Start each process in its own terminal:

```powershell
# Terminal 1, project root
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --http h11 --loop asyncio

# Terminal 2, project root
cd frontend
npm run dev
```

The optional helpers are `./run.ps1 backend`, `./run.ps1 frontend`, and `./run.ps1 test`. The direct commands above also work where script execution is restricted.

### macOS / Linux

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r test/requirements.txt
cp .env.example .env
(cd frontend && npm ci)
# In separate terminals:
bash run.sh backend
bash run.sh frontend
```

Open **http://127.0.0.1:5174**. API documentation is at **http://127.0.0.1:8001/docs**. Use the sample, turn AI off, run a review, inspect findings and Compare, then reopen it from Review history.

### AI configuration

For local Ollama, install/start Ollama, download a model with `ollama pull qwen3:8b`, and set:

```dotenv
AI_PROVIDER=ollama
AI_BASE_URL=http://127.0.0.1:11434
AI_MODEL=qwen3:8b
```

Alternatively set `AI_PROVIDER=openai-compatible`, `AI_BASE_URL` to your provider's API root ending in `/v1`, `AI_MODEL` to a model it supports, and `AI_API_KEY` on the backend. The provider must support Chat Completions and JSON object responses. Compatibility depends on the selected service/model. Restart the backend after configuration changes.

When AI insights are enabled, source is sent to that configured provider. Asking the assistant also sends the saved source and bounded conversation context. API keys remain on the backend. Source and reports are stored unencrypted in the configured database; this application has no user authentication and is intended for a trusted local environment.

### Semgrep and PostgreSQL

On Linux, install optional rules support with:

```bash
backend/.venv/bin/python -m pip install -r backend/requirements-semgrep.txt
```

On Windows, use the Linux Docker stack for Semgrep. Missing Semgrep is shown explicitly; JS/TS static analysis is unavailable without it. AI can still review those languages when configured.

For an existing PostgreSQL database, set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE`. Tables are created on startup. There is no migration framework yet.

### Docker Compose

```bash
docker compose up --build
```

Open **http://127.0.0.1:8080**. Nginx proxies `/api` to FastAPI; the backend and PostgreSQL ports are internal to Compose, not separately exposed on the host. Database data persists in the `reviewlab-data` volume. Docker installs Semgrep alongside Ruff and Bandit.

`DOCKER_AI_BASE_URL` defaults to `http://host.docker.internal:11434`; ensure your AI service accepts connections from Docker, or configure an accessible provider URL. `POSTGRES_PASSWORD` is a local development default; URL-encode special characters if using a password in a database URL. Docker/PostgreSQL runtime verification is still required on a machine with Docker installed.

## GitHub and automated reviews

Enter `owner/repository` or its public GitHub URL under GitHub imports. Public imports may hit unauthenticated rate limits. For private access, set a narrowly scoped read-only `GITHUB_TOKEN` on the backend with repository contents and pull-request read access. No GitHub data is modified.

Using the project's virtual-environment Python:

```bash
python -m backend.cli --repository owner/repository --pr 42 --max-files 3 --output test/reports/pr-review.json --fail-on-high
```

Static analysis is the CLI default. Add `--ai` to use the configured provider. Exit `0` means the selected analyzed files did not meet the requested blocking threshold; `1` indicates high/critical findings when `--fail-on-high` is enabled; `2` indicates no reviews or no completed analyzer on a selected review. Unexpected API/operational errors can also exit nonzero. Inspect `limited` and `skipped` even when the command succeeds; it is not a whole-PR certification.

To activate CI later, copy `test/github-review-workflow.yml` to `.github/workflows/code-review.yml` in your GitHub repository. That optional activation adds GitHub's required fourth directory. The template runs reviewer code from the PR's trusted base revision, reads head files as data, uses read-only permissions, and uploads a JSON report. It does not post comments and has not been run in GitHub Actions here.

## Classes and responsibilities

This is a new standalone project; no classes in the earlier AI Knowledge Hub project were modified.

| Added class | Responsibility |
| --- | --- |
| `Settings` | Validated environment configuration. |
| `Database`, `Base`, `ReviewRecord`, `ChatRecord` | Engine/session setup and SQLAlchemy persistence models. |
| `ReviewRepository` | Save/retrieve reviews, paginated history, and conversation turns. |
| `ToolRunner`, `StaticAnalyzer`, `StaticResult` | Bounded analyzer subprocesses, output normalization, safe-fix copies, and coverage. |
| `AIClient`, `AIUnavailableError` | Provider requests, validated AI output, and recoverable failures. |
| `ReviewService` | Combine static and AI findings, validate locations/suggestions, score, and persist. |
| `AssistantService` | Answer questions with context from the selected saved review. |
| `GitHubClient`, `GitHubError` | Read-only repository/PR requests and controlled errors. |
| `GitHubReviewService` | Shared file selection and PR review orchestration for web and CLI. |
| Pydantic models in `schemas.py` | Validate sources, findings, tool status, review results, history, chat, and GitHub requests. |

React uses function components: `CodeEditor`, `ReviewPanel`, `Comparison`, `Assistant`, `HistoryPanel`, and `GitHubPanel`. There is no unnecessary class hierarchy. Scoring and source metrics are pure functions in `services/metrics.py`.

## Tests and verification

```powershell
# Windows, project root
.\backend\.venv\Scripts\python.exe -m pytest --cov=backend --cov-report=term-missing
cd frontend
npm test
npm run format:check
npm run build
```

On macOS/Linux use `backend/.venv/bin/python` for the Python command. Tests cover real Ruff/Bandit invocation, non-execution of submitted code, input limits, SQLite persistence across restarts, provider fallback and malformed output, chat isolation, GitHub host validation, pinned fork PRs, partial-file handling, CLI report/exit-code behavior, and scoring. HTTP integrations use mocked transports; no credentials are needed to run the suite.

Verified locally: **64 pytest tests pass, 96% backend statement coverage; 3 frontend helper tests pass; TypeScript/Vite production build passes.** Browser checks cover static review, safe-fix comparison, persisted history, per-file trends, and a real public GitHub file import from `pallets/flask`. A 390-pixel mobile viewport had no page-level horizontal overflow; the browser reported no console errors. These figures describe this implementation check, not a guarantee of complete test coverage.

**Not verified live here:** a real LLM response, Semgrep execution, PostgreSQL/Docker runtime, private GitHub authentication, or the hosted CI workflow. The adapters/configuration for these are implemented; they require the relevant runtime or credentials.

On managed Windows systems that block SQLAlchemy's optional native extension, its documented pure-Python build can be installed without changing system security settings:

```powershell
$env:DISABLE_SQLALCHEMY_CEXT='1'
.\backend\.venv\Scripts\python.exe -m pip install --force-reinstall --no-deps --no-binary=sqlalchemy sqlalchemy
```

## Start Reviewlab with one click

After the one-time Windows setup above, double-click **Start Reviewlab.cmd** in File Explorer. It starts both servers and opens http://localhost:5174/ when they respond. AI is disabled for this launch. Keep the two minimized server windows open while using Reviewlab. You can create a desktop shortcut to this file for quick access.
