import importlib.util
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.schemas import Finding, ReviewRequest, ToolStatus

RULES = Path(__file__).resolve().parent.parent / "rules" / "security.yml"
RUFF_RULES = "E4,E7,E9,F,B,UP,SIM,C90"


@dataclass
class StaticResult:
    findings: list[Finding]
    checks: list[ToolStatus]
    improved_code: str | None = None


class ToolRunner:
    """Runs installed analyzers only. Submitted code is never imported or executed."""

    def __init__(self, timeout: int = 25):
        self.timeout = timeout

    def available(self, module: str) -> bool:
        return importlib.util.find_spec(module) is not None

    def run(self, module: str, arguments: list[str], cwd: Path):
        # Do not inherit application API keys into analyzer subprocesses.
        allowed = {
            "PATH",
            "SYSTEMROOT",
            "WINDIR",
            "TEMP",
            "TMP",
            "HOME",
            "USERPROFILE",
            "LOCALAPPDATA",
        }
        env = {
            key: value for key, value in os.environ.items() if key.upper() in allowed
        }
        env.update(
            {
                "PYTHONIOENCODING": "utf-8",
                "PYTHONDONTWRITEBYTECODE": "1",
                "SEMGREP_SEND_METRICS": "off",
            }
        )
        return subprocess.run(
            [sys.executable, "-m", module, *arguments],
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=self.timeout,
            shell=False,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )


class StaticAnalyzer:
    def __init__(self, runner: ToolRunner | None = None):
        self.runner = runner or ToolRunner()

    def analyze(self, request: ReviewRequest) -> StaticResult:
        findings: list[Finding] = []
        checks: list[ToolStatus] = []
        improved = None
        with TemporaryDirectory(prefix="reviewlab-") as directory:
            cwd = Path(directory)
            suffix = Path(request.filename).suffix.lower()
            path = cwd / f"source{suffix}"
            path.write_text(request.code, encoding="utf-8")
            for tool, module in (
                ("Ruff", "ruff"),
                ("Bandit", "bandit"),
                ("Semgrep", "semgrep"),
            ):
                if tool in ("Ruff", "Bandit") and request.language != "python":
                    checks.append(
                        ToolStatus(
                            name=tool, status="skipped", detail="Python files only."
                        )
                    )
                    continue
                if not self.runner.available(module):
                    checks.append(
                        ToolStatus(
                            name=tool,
                            status="unavailable",
                            detail=f"{tool} is not installed. See setup instructions.",
                        )
                    )
                    continue
                try:
                    arguments = self._arguments(tool, path)
                    result = self.runner.run(module, arguments, cwd)
                    if result.returncode not in (0, 1):
                        raise ValueError("Analyzer process failed.")
                    payload = json.loads(result.stdout)
                    parsed = self._parse(tool, payload)
                    findings.extend(parsed)
                    errors = (
                        payload.get("errors", []) if isinstance(payload, dict) else []
                    )
                    checks.append(
                        ToolStatus(
                            name=tool,
                            status="error" if errors else "completed",
                            detail="Some source could not be analyzed."
                            if errors
                            else "Analysis completed.",
                            findings=len(parsed),
                        )
                    )
                    if tool == "Ruff" and parsed:
                        improved = self._safe_fix(path, cwd, request.code)
                except subprocess.TimeoutExpired:
                    checks.append(
                        ToolStatus(
                            name=tool,
                            status="error",
                            detail="Analysis timed out; no clean result claimed.",
                        )
                    )
                except (OSError, ValueError, KeyError, TypeError):
                    checks.append(
                        ToolStatus(
                            name=tool,
                            status="error",
                            detail="Analyzer did not return a valid report.",
                        )
                    )
        return StaticResult(findings=findings, checks=checks, improved_code=improved)

    @staticmethod
    def _arguments(tool: str, path: Path) -> list[str]:
        if tool == "Ruff":
            return [
                "check",
                "--isolated",
                "--no-cache",
                "--ignore-noqa",
                "--select",
                RUFF_RULES,
                "--output-format",
                "json",
                str(path),
            ]
        if tool == "Bandit":
            return ["-q", "-f", "json", "--ignore-nosec", str(path)]
        return [
            "scan",
            "--config",
            str(RULES),
            "--json",
            "--metrics=off",
            "--disable-version-check",
            "--no-git-ignore",
            "--timeout",
            "5",
            "--max-target-bytes",
            "100000",
            str(path),
        ]

    def _safe_fix(self, path: Path, cwd: Path, original: str) -> str | None:
        try:
            result = self.runner.run(
                "ruff",
                [
                    "check",
                    "--isolated",
                    "--no-cache",
                    "--ignore-noqa",
                    "--select",
                    RUFF_RULES,
                    "--fix-only",
                    str(path),
                ],
                cwd,
            )
            candidate = (
                path.read_text(encoding="utf-8") if result.returncode == 0 else original
            )
            return candidate if candidate != original else None
        except (OSError, subprocess.TimeoutExpired):
            return None
        finally:
            # Bandit and Semgrep must always review the original code.
            path.write_text(original, encoding="utf-8")

    @staticmethod
    def _parse(tool: str, payload) -> list[Finding]:
        findings = []
        if tool == "Ruff":
            for item in payload:
                rule = item.get("code") or "syntax"
                bug = rule.startswith(("F", "E9", "B"))
                fix = item.get("fix") or {}
                findings.append(
                    Finding(
                        title=item["message"][:240],
                        severity="medium" if bug else "low",
                        category="bug" if bug else "quality",
                        line=item["location"]["row"],
                        end_line=item.get("end_location", {}).get("row"),
                        explanation=item["message"],
                        suggestion=fix.get("message")
                        or "Inspect this location and resolve the reported rule.",
                        tool="Ruff",
                        rule=rule,
                        confidence="high",
                    )
                )
        elif tool == "Bandit":
            for item in payload.get("results", []):
                findings.append(
                    Finding(
                        title=item["issue_text"][:240],
                        severity=item["issue_severity"].lower(),
                        category="security",
                        line=item["line_number"],
                        explanation=item["issue_text"],
                        suggestion="Validate the input and replace the risky operation with a safer API. Confirm applicability in context.",
                        tool="Bandit",
                        rule=item["test_id"],
                        confidence=item["issue_confidence"].lower(),
                    )
                )
        else:
            for item in payload.get("results", []):
                extra = item["extra"]
                metadata = extra.get("metadata", {})
                findings.append(
                    Finding(
                        title=extra["message"][:240],
                        severity={
                            "ERROR": "high",
                            "WARNING": "medium",
                            "INFO": "low",
                        }.get(extra.get("severity"), "medium"),
                        category=metadata.get("category", "security"),
                        line=item["start"]["line"],
                        end_line=item["end"]["line"],
                        explanation=extra["message"],
                        suggestion=metadata.get(
                            "suggestion",
                            "Inspect the matched operation and validate its inputs.",
                        ),
                        tool="Semgrep",
                        rule=item["check_id"],
                        confidence="medium",
                    )
                )
        return findings
