from datetime import datetime, timezone
from uuid import uuid4

from backend.database import Database
from backend.repository import ReviewRepository
from backend.schemas import Finding, ReviewResponse
from backend.services.metrics import code_metrics, normalize_findings, quality_score


def test_python_metrics_count_branches_and_ignore_nested_function_bodies():
    metrics = code_metrics(
        "def outer(x):\n    def inner(y):\n        if y: return 1\n    if x: return 2\n",
        "python",
    )
    assert metrics.functions == 2
    assert metrics.max_complexity == 2


def test_non_python_complexity_is_not_fabricated():
    metrics = code_metrics("const x = 1;", "typescript")
    assert metrics.max_complexity is None
    assert metrics.functions is None


def test_score_is_bounded_and_missing_coverage_is_explicit():
    findings = [
        Finding(
            title="Risk",
            severity="critical",
            category="security",
            line=i + 1,
            explanation="Risk",
        )
        for i in range(10)
    ]
    metrics = code_metrics("print(1)", "python")
    assert quality_score(findings, metrics, True)[0] == 0
    assert quality_score([], metrics, True)[0] == 100
    assert quality_score([], metrics, False)[0] is None


def test_normalization_rejects_invalid_lines_and_removes_duplicates():
    first = Finding(
        title="Risk",
        severity="high",
        category="security",
        line=2,
        end_line=99,
        explanation="Risk",
    )
    bad = first.model_copy(update={"line": 40})
    results = normalize_findings([first, first.model_copy(), bad], 4)
    assert len(results) == 1
    assert results[0].end_line == 4
    assert results[0].id


def test_review_and_chat_survive_database_restart(tmp_path):
    url = "sqlite:///" + (tmp_path / "reviews.db").as_posix()
    database = Database(url)
    database.create_tables()
    repository = ReviewRepository(database)
    review = ReviewResponse(
        id=str(uuid4()),
        created_at=datetime.now(timezone.utc).isoformat(),
        filename="a.py",
        language="python",
        code="print(1)",
        origin="editor",
        summary="Checked",
        findings=[],
        checks=[],
        metrics=code_metrics("print(1)", "python"),
        score=None,
        score_explanation="No checks",
        improved_code=None,
        improvement_source=None,
        change_explanation="",
        duration_ms=1,
        content_hash="a" * 64,
    )
    repository.save(review)
    repository.add_chat(review.id, "Why?", "Because.")
    database.engine.dispose()
    reopened = Database(url)
    reopened.create_tables()
    restored = ReviewRepository(reopened)
    assert restored.get(review.id) == review
    assert restored.chat_history(review.id)[0].answer == "Because."
    reopened.engine.dispose()
