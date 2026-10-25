"""Run a bounded PR snapshot review from a terminal or CI workflow."""

import argparse
import json
from pathlib import Path

from backend.config import get_settings
from backend.database import Database
from backend.repository import ReviewRepository
from backend.schemas import PullRequestRequest
from backend.services.ai_client import AIClient
from backend.services.github_client import GitHubClient
from backend.services.github_review_service import GitHubReviewService
from backend.services.review_service import ReviewService
from backend.services.static_analyzer import StaticAnalyzer, ToolRunner


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True, help="owner/repository")
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--max-files", type=int, default=3, choices=range(1, 6))
    parser.add_argument(
        "--ai", action="store_true", help="Send source to the configured AI provider"
    )
    parser.add_argument("--output", default="test/reports/pr-review.json")
    parser.add_argument("--fail-on-high", action="store_true")
    args = parser.parse_args()
    settings = get_settings()
    database = Database(settings.database_url)
    database.create_tables()
    try:
        reviewer = ReviewService(
            StaticAnalyzer(ToolRunner(settings.analyzer_timeout)),
            AIClient(settings),
            ReviewRepository(database),
        )
        service = GitHubReviewService(GitHubClient(settings.github_token), reviewer)
        result = service.review_pull_request(
            PullRequestRequest(
                repository=args.repository,
                number=args.pr,
                max_files=args.max_files,
                include_ai=args.ai,
            )
        )
        result["reviews"] = [
            review.model_dump(mode="json") for review in result["reviews"]
        ]
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"Saved {len(result['reviews'])} file reviews to {output}.")
        if result["skipped"] or result["limited"]:
            print(
                "Partial coverage: inspect skipped files and scope in the JSON report."
            )
        if not result["reviews"]:
            return 2
        if any(
            not any(check["status"] == "completed" for check in review["checks"])
            for review in result["reviews"]
        ):
            return 2
        if args.fail_on_high and any(
            f["severity"] in ("high", "critical")
            for review in result["reviews"]
            for f in review["findings"]
        ):
            return 1
        return 0
    finally:
        database.engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
