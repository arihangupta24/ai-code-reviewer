import base64
import binascii
import re
from pathlib import PurePosixPath
from urllib.parse import quote, urlparse

import httpx

from backend.config import MAX_CODE_BYTES
from backend.schemas import EXTENSIONS, ReviewRequest, clean_filename


class GitHubError(RuntimeError):
    pass


class GitHubClient:
    """Read-only GitHub REST integration. Never clones or executes repository code."""

    def __init__(self, token: str = "", transport=None):
        self.token = token
        self.transport = transport

    @staticmethod
    def repository_name(value: str) -> str:
        value = value.strip().rstrip("/")
        if value.startswith("https://"):
            url = urlparse(value)
            if url.netloc != "github.com" or url.query or url.fragment:
                raise ValueError("Use a github.com repository URL or owner/repository.")
            value = url.path.strip("/")
        value = value.removesuffix(".git")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", value):
            raise ValueError("Use owner/repository, such as pallets/flask.")
        if any(part in (".", "..") for part in value.split("/")):
            raise ValueError("Invalid repository name.")
        return value

    def _get(self, path: str, params=None):
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        try:
            with httpx.Client(
                base_url="https://api.github.com",
                headers=headers,
                timeout=20,
                transport=self.transport,
                follow_redirects=False,
            ) as client:
                response = client.get(path, params=params)
                if response.status_code in (403, 429):
                    raise GitHubError(
                        "GitHub rate limit or access restriction. Configure GITHUB_TOKEN or try later."
                    )
                if response.status_code == 404:
                    raise GitHubError(
                        "Repository, ref or file not found. Private repositories require an authorized token."
                    )
                response.raise_for_status()
                if len(response.content) > 8_000_000:
                    raise GitHubError(
                        "GitHub response is too large for this local reviewer."
                    )
                return response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise GitHubError(
                "GitHub could not be reached or returned an invalid response."
            ) from error

    def tree(self, repository: str, ref: str = ""):
        repo = self.repository_name(repository)
        if not ref:
            ref = self._get(f"/repos/{repo}")["default_branch"]
        # Resolve once so browsing and subsequent file imports use the same commit.
        commit = self._get(f"/repos/{repo}/commits/{quote(ref, safe='')}")["sha"]
        tree = self._get(
            f"/repos/{repo}/git/trees/{quote(commit, safe='')}", {"recursive": "1"}
        )
        if tree.get("truncated"):
            raise GitHubError(
                "This repository tree is too large. Use a smaller repository or paste the target file."
            )
        files = []
        for item in tree.get("tree", []):
            path = item.get("path", "")
            # Symlinks (120000), submodules and dependency/build folders are excluded.
            if item.get("type") != "blob" or item.get("mode") not in (
                "100644",
                "100755",
            ):
                continue
            if any(
                part in ("node_modules", ".venv", "venv", "dist", "build", "vendor")
                for part in path.split("/")
            ):
                continue
            if (
                PurePosixPath(path).suffix.lower() not in EXTENSIONS
                or item.get("size", 0) > MAX_CODE_BYTES
            ):
                continue
            try:
                clean_filename(path)
            except ValueError:
                continue
            files.append({"path": path, "size": item.get("size", 0)})
        files.sort(key=lambda item: item["path"])
        return {
            "repository": repo,
            "ref": commit,
            "files": files[:500],
            "total": len(files),
            "limited": len(files) > 500,
        }

    def file(
        self, repository: str, path: str, ref: str, include_ai: bool
    ) -> ReviewRequest:
        repo = self.repository_name(repository)
        path = clean_filename(path)
        payload = self._get(
            f"/repos/{repo}/contents/{quote(path, safe='/')}",
            {"ref": ref} if ref else None,
        )
        if (
            not isinstance(payload, dict)
            or payload.get("type") != "file"
            or payload.get("encoding") != "base64"
        ):
            raise GitHubError("Select a regular UTF-8 source file.")
        if payload.get("size", MAX_CODE_BYTES + 1) > MAX_CODE_BYTES:
            raise GitHubError("Source file exceeds the 100 KB limit.")
        try:
            raw = base64.b64decode("".join(payload["content"].split()), validate=True)
            if len(raw) > MAX_CODE_BYTES:
                raise GitHubError("Source file exceeds the 100 KB limit.")
            code = raw.decode("utf-8-sig")
        except (UnicodeDecodeError, binascii.Error, KeyError) as error:
            raise GitHubError("Source file is not valid UTF-8 text.") from error
        return ReviewRequest(filename=path, code=code, include_ai=include_ai)

    def pull_request(self, repository: str, number: int, max_files: int = 3):
        repo = self.repository_name(repository)
        pr = self._get(f"/repos/{repo}/pulls/{number}")
        head = pr.get("head", {})
        head_repo = head.get("repo") or {}
        if not head_repo.get("full_name") or not head.get("sha"):
            raise GitHubError(
                "The pull request's source repository is no longer available."
            )
        source_repo = self.repository_name(head_repo["full_name"])
        changed = self._get(f"/repos/{repo}/pulls/{number}/files", {"per_page": 100})
        selected, skipped = [], []
        for item in changed:
            path = item["filename"]
            if (
                item.get("status") == "removed"
                or PurePosixPath(path).suffix.lower() not in EXTENSIONS
            ):
                skipped.append(
                    {"path": path, "reason": "Removed file or unsupported language."}
                )
            elif len(selected) >= max_files:
                skipped.append(
                    {"path": path, "reason": f"Per-request limit of {max_files} files."}
                )
            else:
                selected.append(path)
        return {
            "repository": repo,
            "source_repository": source_repo,
            "ref": head["sha"],
            "number": number,
            "title": pr.get("title", f"Pull request #{number}"),
            "url": f"https://github.com/{repo}/pull/{number}",
            "files": selected,
            "skipped": skipped,
            "limited": pr.get("changed_files", len(changed)) > len(changed),
        }
