import json
from unittest.mock import Mock

import pytest

from backend import cli
from backend.config import Settings


@pytest.mark.parametrize(
    ("checks", "findings", "has_review", "expected"),
    [
        ([{"status": "completed"}], [], True, 0),
        ([{"status": "completed"}], [{"severity": "high"}], True, 1),
        ([{"status": "unavailable"}], [], True, 2),
        ([], [], False, 2),
    ],
    ids=["pass", "blocking-finding", "missing-coverage", "no-files"],
)
def test_cli_writes_report_and_returns_meaningful_exit_code(
    tmp_path, monkeypatch, checks, findings, has_review, expected
):
    output = tmp_path / "report.json"
    monkeypatch.setattr(
        "sys.argv",
        [
            "review",
            "--repository",
            "owner/repo",
            "--pr",
            "7",
            "--output",
            str(output),
            "--fail-on-high",
        ],
    )
    monkeypatch.setattr(
        cli,
        "get_settings",
        lambda: Settings(
            _env_file=None, database_url="sqlite://", ai_provider="disabled"
        ),
    )
    review = Mock()
    review.model_dump.return_value = {"checks": checks, "findings": findings}
    service = Mock()
    service.review_pull_request.return_value = {
        "reviews": [review] if has_review else [],
        "skipped": [{"path": "unsupported.txt", "reason": "Unsupported extension"}],
        "limited": False,
    }
    monkeypatch.setattr(cli, "GitHubReviewService", lambda *_: service)
    assert cli.main() == expected
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["skipped"][0]["path"] == "unsupported.txt"
    assert len(report["reviews"]) == int(has_review)
    request = service.review_pull_request.call_args.args[0]
    assert request.number == 7
    assert request.include_ai is False
