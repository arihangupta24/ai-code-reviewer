from unittest.mock import Mock

from backend.schemas import PullRequestRequest
from backend.services.github_client import GitHubError
from backend.services.github_review_service import GitHubReviewService


def test_pr_review_pins_head_and_keeps_successful_files():
    github, reviewer = Mock(), Mock()
    github.pull_request.return_value = {
        "repository": "owner/repo",
        "source_repository": "fork/repo",
        "ref": "head123",
        "files": ["good.py", "large.py"],
        "skipped": [],
        "title": "Fix",
        "url": "https://github.com/owner/repo/pull/2",
        "limited": False,
    }
    github.file.side_effect = ["source-request", GitHubError("File too large")]
    reviewer.review.return_value = "saved-review"
    result = GitHubReviewService(github, reviewer).review_pull_request(
        PullRequestRequest(repository="owner/repo", number=2, include_ai=False)
    )
    assert result["reviews"] == ["saved-review"]
    assert result["skipped"] == [{"path": "large.py", "reason": "File too large"}]
    assert github.file.call_args_list[0].args == (
        "fork/repo",
        "good.py",
        "head123",
        False,
    )
    reviewer.review.assert_called_once_with(
        "source-request", origin="pr:owner/repo#2@head123"
    )
