import ast
import hashlib
from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from backend.repository import ReviewRepository
from backend.schemas import ReviewRequest, ReviewResponse, ToolStatus
from backend.services.ai_client import AIClient, AIUnavailableError
from backend.services.metrics import code_metrics, normalize_findings, quality_score
from backend.services.static_analyzer import StaticAnalyzer


class ReviewService:
    def __init__(
        self, analyzer: StaticAnalyzer, ai: AIClient, repository: ReviewRepository
    ):
        self.analyzer = analyzer
        self.ai = ai
        self.repository = repository

    def review(self, request: ReviewRequest, origin: str = "editor") -> ReviewResponse:
        started = perf_counter()
        static = self.analyzer.analyze(request)
        findings = static.findings
        checks = static.checks
        improved = static.improved_code
        improvement_source = "Ruff safe fixes" if improved else None
        explanation = (
            "Ruff applied its available safe fixes to a temporary copy. Review and test the result before using it."
            if improved
            else ""
        )
        summary = "Static analysis completed. Inspect each finding in the context of your application."
        if request.include_ai:
            try:
                ai = self.ai.review(request, findings)
                valid_ai = normalize_findings(
                    ai.findings, len(request.code.splitlines())
                )
                rejected = len(ai.findings) - len(valid_ai)
                findings.extend(valid_ai)
                summary = ai.summary
                checks.append(
                    ToolStatus(
                        name="AI",
                        status="completed",
                        findings=len(valid_ai),
                        detail=f"Reviewed with {self.ai.settings.ai_model}. "
                        + (
                            f"Discarded {rejected} findings with invalid or duplicate locations."
                            if rejected
                            else "Suggestions require human review."
                        ),
                    )
                )
                if (
                    ai.improved_code
                    and ai.improved_code.strip()
                    and ai.improved_code != request.code
                ):
                    syntax_ok = True
                    if request.language == "python":
                        try:
                            ast.parse(ai.improved_code)
                        except SyntaxError:
                            syntax_ok = False
                    if syntax_ok:
                        improved, improvement_source = ai.improved_code, "AI suggestion"
                        explanation = (
                            ai.change_explanation
                            or "AI-generated changes. Review behavior and run your tests before applying."
                        )
                    else:
                        checks[
                            -1
                        ].detail += " Suggested Python code was discarded because it did not parse."
            except AIUnavailableError as error:
                checks.append(
                    ToolStatus(name="AI", status="unavailable", detail=str(error))
                )
        else:
            checks.append(
                ToolStatus(
                    name="AI",
                    status="skipped",
                    detail="AI insights were turned off for this review.",
                )
            )
        metrics = code_metrics(request.code, request.language)
        findings = normalize_findings(findings, metrics.lines)
        analyzed = any(check.status == "completed" for check in checks)
        if not analyzed:
            summary = "No analyzer completed. Configure an available analyzer or AI provider and try again."
        elif not findings and not any(
            c.name == "AI" and c.status == "completed" for c in checks
        ):
            summary = "No findings from the completed static checks. Review tool coverage before interpreting this result."
        score, score_explanation = quality_score(findings, metrics, analyzed)
        result = ReviewResponse(
            id=str(uuid4()),
            created_at=datetime.now(timezone.utc).isoformat(),
            filename=request.filename,
            language=request.language,
            code=request.code,
            origin=origin,
            summary=summary,
            findings=findings,
            checks=checks,
            metrics=metrics,
            score=score,
            score_explanation=score_explanation,
            improved_code=improved,
            improvement_source=improvement_source,
            change_explanation=explanation,
            duration_ms=round((perf_counter() - started) * 1000),
            content_hash=hashlib.sha256(request.code.encode()).hexdigest(),
        )
        return self.repository.save(result)
