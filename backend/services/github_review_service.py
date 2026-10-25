from backend.schemas import PullRequestRequest
from backend.services.github_client import GitHubClient, GitHubError
from backend.services.review_service import ReviewService


class GitHubReviewService:
    """Shared PR orchestration for the web app and the automation CLI."""

    def __init__(self, github: GitHubClient, reviewer: ReviewService):
        self.github = github
        self.reviewer = reviewer

    def review_pull_request(self, request: PullRequestRequest) -> dict:
        pr = self.github.pull_request(
            request.repository, request.number, request.max_files
        )
        reviews, skipped = [], list(pr["skipped"])
        for path in pr["files"]:
            try:
                source = self.github.file(
                    pr["source_repository"], path, pr["ref"], request.include_ai
                )
                origin = f"pr:{pr['repository']}#{request.number}@{pr['ref']}"
                reviews.append(self.reviewer.review(source, origin=origin))
            except (GitHubError, ValueError) as error:
                skipped.append(
                    {
                        "path": path,
                        "reason": str(error)
                        if isinstance(error, GitHubError)
                        else "File exceeds supported source limits.",
                    }
                )
        return {
            "title": pr["title"],
            "url": pr["url"],
            "ref": pr["ref"],
            "reviews": reviews,
            "skipped": skipped,
            "limited": pr["limited"],
            "scope": "Full head-version snapshots of selected changed files. Results are not posted to GitHub.",
        }
