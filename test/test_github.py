import base64

import httpx
import pytest

from backend.services.github_client import GitHubClient, GitHubError


def client_for(handler):
    return GitHubClient(transport=httpx.MockTransport(handler))


@pytest.mark.parametrize(
    "value",
    [
        "https://evil.test/a/b",
        "../x",
        "a/..",
        "a/b/tree/main",
        "https://github.com@evil.test/a/b",
        "http://127.0.0.1/a/b",
    ],
)
def test_repository_validation(value):
    with pytest.raises(ValueError):
        GitHubClient.repository_name(value)


def test_repository_url_normalization():
    assert (
        GitHubClient.repository_name("https://github.com/pallets/flask.git/")
        == "pallets/flask"
    )


def test_tree_is_pinned_to_commit_and_filters_symlinks_and_large_files():
    def handler(request):
        path = request.url.path
        if path == "/repos/org/repo":
            return httpx.Response(200, json={"default_branch": "main"})
        if path.endswith("/commits/main"):
            return httpx.Response(200, json={"sha": "abc123"})
        assert path.endswith("/git/trees/abc123")
        return httpx.Response(
            200,
            json={
                "tree": [
                    {"path": "src/a.py", "type": "blob", "mode": "100644", "size": 30},
                    {"path": "link.py", "type": "blob", "mode": "120000", "size": 30},
                    {
                        "path": "huge.py",
                        "type": "blob",
                        "mode": "100644",
                        "size": 100001,
                    },
                    {
                        "path": "node_modules/x.js",
                        "type": "blob",
                        "mode": "100644",
                        "size": 30,
                    },
                    {"path": "readme.md", "type": "blob", "mode": "100644", "size": 30},
                ]
            },
        )

    result = client_for(handler).tree("org/repo")
    assert result["ref"] == "abc123"
    assert result["files"] == [{"path": "src/a.py", "size": 30}]


def test_file_uses_api_content_not_remote_download_url():
    def handler(request):
        assert request.url.host == "api.github.com"
        assert request.url.params["ref"] == "abc123"
        return httpx.Response(
            200,
            json={
                "type": "file",
                "encoding": "base64",
                "size": 8,
                "content": base64.b64encode(b"print(1)").decode(),
                "download_url": "https://evil.test/payload",
            },
        )

    source = client_for(handler).file("org/repo", "a.py", "abc123", False)
    assert source.code == "print(1)"


@pytest.mark.parametrize("status", [403, 404, 429, 500])
def test_github_errors_are_reported(status):
    github = client_for(lambda request: httpx.Response(status))
    with pytest.raises(GitHubError):
        github.tree("org/repo")


def test_pull_request_uses_fork_head_and_reports_skipped_files():
    def handler(request):
        if request.url.path.endswith("/files"):
            return httpx.Response(
                200,
                json=[
                    {"filename": "one.py", "status": "modified"},
                    {"filename": "two.py", "status": "modified"},
                    {"filename": "gone.py", "status": "removed"},
                ],
            )
        return httpx.Response(
            200,
            json={
                "title": "Change",
                "head": {"repo": {"full_name": "fork/repo"}, "sha": "head123"},
                "changed_files": 3,
            },
        )

    pr = client_for(handler).pull_request("org/repo", 42, 1)
    assert pr["source_repository"] == "fork/repo"
    assert pr["ref"] == "head123"
    assert pr["files"] == ["one.py"]
    assert len(pr["skipped"]) == 2


def test_truncated_tree_is_not_presented_as_complete():
    def handler(request):
        if "/commits/" in request.url.path:
            return httpx.Response(200, json={"sha": "abc"})
        return httpx.Response(200, json={"truncated": True, "tree": []})

    with pytest.raises(GitHubError, match="too large"):
        client_for(handler).tree("org/repo", "main")
