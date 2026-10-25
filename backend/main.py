from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from backend.config import MAX_CODE_BYTES, Settings, get_settings
from backend.database import Database
from backend.repository import ReviewRepository
from backend.schemas import (
    ChatRequest,
    ChatTurn,
    GitHubFileRequest,
    HistoryResponse,
    PullRequestRequest,
    RepositoryRequest,
    ReviewRequest,
    ReviewResponse,
)
from backend.services.ai_client import AIClient, AIUnavailableError
from backend.services.assistant_service import AssistantService
from backend.services.github_client import GitHubClient, GitHubError
from backend.services.review_service import ReviewService
from backend.services.github_review_service import GitHubReviewService
from backend.services.static_analyzer import StaticAnalyzer, ToolRunner


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application):
        database = Database(config.database_url)
        database.create_tables()
        repository = ReviewRepository(database)
        ai = AIClient(config)
        analyzer = StaticAnalyzer(ToolRunner(config.analyzer_timeout))
        application.state.repository = repository
        application.state.reviewer = ReviewService(analyzer, ai, repository)
        application.state.assistant = AssistantService(ai, repository)
        application.state.github = GitHubClient(config.github_token)
        application.state.analyzer = analyzer
        yield
        database.engine.dispose()

    app = FastAPI(
        title="Reviewlab - AI Code Reviewer", version="1.0.0", lifespan=lifespan
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(KeyError)
    async def not_found(_request, _error):
        return JSONResponse(status_code=404, content={"detail": "Review not found."})

    @app.exception_handler(AIUnavailableError)
    async def ai_unavailable(_request, error):
        return JSONResponse(status_code=503, content={"detail": str(error)})

    @app.exception_handler(GitHubError)
    async def github_error(_request, error):
        return JSONResponse(status_code=502, content={"detail": str(error)})

    @app.exception_handler(ValueError)
    async def invalid_input(_request, _error):
        return JSONResponse(
            status_code=400,
            content={
                "detail": "Invalid source or repository input. Check the filename, repository and ref."
            },
        )

    @app.get("/api/health")
    def health(request: Request):
        runner = request.app.state.analyzer.runner
        return {
            "status": "ok",
            "ai_provider": config.ai_provider,
            "ai_model": config.ai_model,
            "database": "PostgreSQL"
            if config.database_url.startswith("postgresql")
            else "SQLite",
            "tools": {
                name: runner.available(name) for name in ("ruff", "bandit", "semgrep")
            },
            "github_token_configured": bool(config.github_token),
        }

    @app.post("/api/reviews", response_model=ReviewResponse, status_code=201)
    def review(body: ReviewRequest, request: Request):
        if len(body.code.encode()) > MAX_CODE_BYTES:
            raise HTTPException(
                status_code=413, detail="Source exceeds the 100 KB limit."
            )
        return request.app.state.reviewer.review(body)

    @app.post("/api/reviews/upload", response_model=ReviewResponse, status_code=201)
    def upload(
        request: Request, file: UploadFile = File(...), include_ai: bool = Form(True)
    ):
        try:
            raw = file.file.read(MAX_CODE_BYTES + 1)
            if len(raw) > MAX_CODE_BYTES:
                raise HTTPException(
                    status_code=413, detail="Source exceeds the 100 KB limit."
                )
            try:
                body = ReviewRequest(
                    filename=file.filename or "review.py",
                    code=raw.decode("utf-8-sig"),
                    include_ai=include_ai,
                )
            except (UnicodeDecodeError, ValidationError) as error:
                raise HTTPException(
                    status_code=422,
                    detail="Upload a supported UTF-8 source file with at most 60,000 characters.",
                ) from error
            return request.app.state.reviewer.review(body, origin="upload")
        finally:
            file.file.close()

    @app.get("/api/reviews", response_model=HistoryResponse)
    def history(
        request: Request,
        limit: int = Query(50, ge=1, le=100),
        offset: int = Query(0, ge=0),
        filename: str | None = Query(None, max_length=200),
    ):
        return request.app.state.repository.history(limit, offset, filename)

    @app.get("/api/reviews/{review_id}", response_model=ReviewResponse)
    def get_review(review_id: str, request: Request):
        return request.app.state.repository.get(review_id)

    @app.get("/api/reviews/{review_id}/chat", response_model=list[ChatTurn])
    def chat_history(review_id: str, request: Request):
        return request.app.state.repository.chat_history(review_id)

    @app.post("/api/reviews/{review_id}/chat", response_model=ChatTurn)
    def chat(review_id: str, body: ChatRequest, request: Request):
        return request.app.state.assistant.ask(review_id, body.question)

    @app.post("/api/github/tree")
    def repository_tree(body: RepositoryRequest, request: Request):
        return request.app.state.github.tree(body.repository, body.ref)

    @app.post("/api/github/review-file", response_model=ReviewResponse, status_code=201)
    def github_file(body: GitHubFileRequest, request: Request):
        github = request.app.state.github
        source = github.file(body.repository, body.path, body.ref, body.include_ai)
        repo = github.repository_name(body.repository)
        return request.app.state.reviewer.review(
            source, origin=f"github:{repo}@{body.ref or 'default'}"
        )

    @app.post("/api/github/review-pr")
    def github_pr(body: PullRequestRequest, request: Request):
        service = GitHubReviewService(
            request.app.state.github, request.app.state.reviewer
        )
        return service.review_pull_request(body)

    return app


app = create_app()
