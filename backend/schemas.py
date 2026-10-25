from pathlib import PurePosixPath
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from backend.config import MAX_CODE_CHARACTERS

Language = Literal["python", "javascript", "typescript"]
Severity = Literal["critical", "high", "medium", "low", "info"]
Category = Literal["security", "bug", "performance", "quality"]
EXTENSIONS = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
}


def clean_filename(value: str) -> str:
    value = value.replace("\\", "/").strip()
    path = PurePosixPath(value)
    if (
        not value
        or len(value) > 200
        or path.is_absolute()
        or ":" in value
        or any(part in ("", ".", "..") for part in value.split("/"))
        or any(ord(char) < 32 for char in value)
    ):
        raise ValueError("Use a relative source-file name without parent directories.")
    if path.suffix.lower() not in EXTENSIONS:
        raise ValueError("Supported files: .py, .js, .jsx, .ts and .tsx.")
    return value


class ReviewRequest(BaseModel):
    filename: str = "review.py"
    code: str = Field(min_length=1, max_length=MAX_CODE_CHARACTERS)
    include_ai: bool = True

    _filename = field_validator("filename")(clean_filename)

    @field_validator("code")
    @classmethod
    def meaningful_code(cls, value: str) -> str:
        if not value.strip() or "\x00" in value:
            raise ValueError("Provide non-empty text source code.")
        return value

    @property
    def language(self) -> Language:
        return EXTENSIONS[PurePosixPath(self.filename).suffix.lower()]


class Finding(BaseModel):
    id: str = ""
    title: str = Field(min_length=1, max_length=240)
    severity: Severity
    category: Category
    line: int = Field(ge=1)
    end_line: int | None = Field(default=None, ge=1)
    explanation: str = Field(min_length=1, max_length=5000)
    suggestion: str = Field(default="", max_length=5000)
    rule: str = ""
    tool: str = "AI"
    confidence: Literal["high", "medium", "low"] = "medium"


class ToolStatus(BaseModel):
    name: str
    status: Literal["completed", "skipped", "unavailable", "error"]
    detail: str
    findings: int = 0


class CodeMetrics(BaseModel):
    lines: int
    nonempty_lines: int
    functions: int | None = None
    max_complexity: int | None = None


class AIReview(BaseModel):
    summary: str = Field(max_length=3000)
    findings: list[Finding] = Field(default_factory=list, max_length=30)
    improved_code: str | None = Field(default=None, max_length=MAX_CODE_CHARACTERS)
    change_explanation: str = Field(default="", max_length=3000)


class ReviewResponse(BaseModel):
    id: str
    created_at: str
    filename: str
    language: Language
    code: str
    origin: str
    summary: str
    findings: list[Finding]
    checks: list[ToolStatus]
    metrics: CodeMetrics
    score: int | None
    score_explanation: str
    improved_code: str | None
    improvement_source: str | None
    change_explanation: str
    duration_ms: int
    content_hash: str


class ReviewSummary(BaseModel):
    id: str
    created_at: str
    filename: str
    language: Language
    score: int | None
    finding_count: int
    high_count: int
    origin: str
    content_hash: str


class HistoryResponse(BaseModel):
    reviews: list[ReviewSummary]
    total: int


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)

    @field_validator("question")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Please enter a question.")
        return value.strip()


class ChatTurn(BaseModel):
    question: str
    answer: str
    created_at: str


class RepositoryRequest(BaseModel):
    repository: str = Field(min_length=3, max_length=200)
    ref: str = Field(default="", max_length=200)


class GitHubFileRequest(RepositoryRequest):
    path: str
    include_ai: bool = True
    _path = field_validator("path")(clean_filename)


class PullRequestRequest(BaseModel):
    repository: str = Field(min_length=3, max_length=200)
    number: int = Field(gt=0)
    include_ai: bool = False
    max_files: int = Field(default=3, ge=1, le=5)
