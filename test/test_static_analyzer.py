import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from backend.schemas import ReviewRequest
from backend.services.static_analyzer import StaticAnalyzer, ToolRunner


class LocalRunner(ToolRunner):
    def available(self, module):
        # Semgrep is optional on Windows; the real Ruff/Bandit tests stay offline.
        return module != "semgrep" and super().available(module)


def test_real_python_analyzers_find_security_and_bug_patterns():
    source = "import os\nimport subprocess\npassword = 'demo-password'\nsubprocess.run(user_input, shell=True)\n"
    result = StaticAnalyzer(LocalRunner()).analyze(
        ReviewRequest(filename="sample.py", code=source)
    )
    assert any(f.rule == "F821" for f in result.findings)
    assert any(f.tool == "Bandit" and f.category == "security" for f in result.findings)
    assert {c.name for c in result.checks if c.status == "completed"} == {
        "Ruff",
        "Bandit",
    }
    assert next(c for c in result.checks if c.name == "Semgrep").status == "unavailable"
    assert result.improved_code is not None
    assert "import os" not in result.improved_code


def test_submitted_code_is_not_executed(tmp_path):
    marker = tmp_path / "should-not-exist.txt"
    source = f"from pathlib import Path\nPath({str(marker)!r}).write_text('executed')\n"
    result = StaticAnalyzer(LocalRunner()).analyze(ReviewRequest(code=source))
    assert not marker.exists()
    assert any(c.status == "completed" for c in result.checks)


def test_safe_fixes_do_not_change_input_for_other_analyzers():
    runner = Mock()
    runner.available.side_effect = lambda module: module != "semgrep"
    observations = []

    def run(module, args, cwd):
        path = Path(args[-1])
        if module == "ruff" and "--fix-only" in args:
            path.write_text("print('fixed')\n")
            return SimpleNamespace(returncode=0, stdout="")
        if module == "ruff":
            return SimpleNamespace(
                returncode=1,
                stdout='[{"code":"F401","message":"unused import","location":{"row":1}}]',
            )
        observations.append(path.read_text())
        return SimpleNamespace(returncode=0, stdout='{"results":[],"errors":[]}')

    runner.run.side_effect = run
    code = "import os\nprint('original')\n"
    result = StaticAnalyzer(runner).analyze(ReviewRequest(code=code))
    assert observations == [code]
    assert result.improved_code == "print('fixed')\n"


def test_unavailable_js_analyzers_do_not_claim_clean_scan():
    runner = Mock()
    runner.available.return_value = False
    result = StaticAnalyzer(runner).analyze(
        ReviewRequest(filename="app.ts", code="eval(input)")
    )
    assert [check.status for check in result.checks] == [
        "skipped",
        "skipped",
        "unavailable",
    ]
    runner.run.assert_not_called()


def test_timeout_and_invalid_json_are_reported():
    runner = Mock()
    runner.available.side_effect = lambda name: name != "semgrep"
    runner.run.side_effect = [
        subprocess.TimeoutExpired("ruff", 1),
        SimpleNamespace(returncode=0, stdout="not json"),
    ]
    result = StaticAnalyzer(runner).analyze(ReviewRequest(code="print(1)"))
    assert [check.status for check in result.checks] == [
        "error",
        "error",
        "unavailable",
    ]


def test_tool_runner_never_uses_shell_and_drops_secrets(tmp_path, monkeypatch):
    recorded = {}

    def fake_run(command, **kwargs):
        recorded.update(command=command, **kwargs)
        return SimpleNamespace(returncode=0, stdout="[]")

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setenv("AI_API_KEY", "must-not-be-inherited")
    ToolRunner().run("ruff", ["check", "source.py"], tmp_path)
    assert recorded["shell"] is False
    assert "AI_API_KEY" not in recorded["env"]
    assert recorded["command"][1:3] == ["-m", "ruff"]


def test_semgrep_json_mapping():
    findings = StaticAnalyzer._parse(
        "Semgrep",
        {
            "results": [
                {
                    "check_id": "dynamic-eval",
                    "start": {"line": 2},
                    "end": {"line": 2},
                    "extra": {
                        "severity": "ERROR",
                        "message": "Unsafe eval",
                        "metadata": {"category": "security"},
                    },
                }
            ]
        },
    )
    assert findings[0].severity == "high"
    assert findings[0].line == 2
