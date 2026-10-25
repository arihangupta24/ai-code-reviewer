import ast
import hashlib

from backend.schemas import CodeMetrics, Finding

WEIGHTS = {"critical": 25, "high": 12, "medium": 5, "low": 2, "info": 1}


def code_metrics(code: str, language: str) -> CodeMetrics:
    lines = code.splitlines()
    result = CodeMetrics(
        lines=len(lines), nonempty_lines=sum(bool(line.strip()) for line in lines)
    )
    if language != "python":
        return result
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return result
    functions = [
        node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    result.functions = len(functions)

    # A documented branch-count approximation, not a full maintainability index.
    def complexity(function):
        total = 1

        def visit(node):
            nonlocal total
            if node is not function and isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)
            ):
                return
            if isinstance(
                node,
                (
                    ast.If,
                    ast.For,
                    ast.AsyncFor,
                    ast.While,
                    ast.IfExp,
                    ast.ExceptHandler,
                    ast.comprehension,
                ),
            ):
                total += 1
            if isinstance(node, ast.BoolOp):
                total += len(node.values) - 1
            if isinstance(node, ast.Match):
                total += max(0, len(node.cases) - 1)
            for child in ast.iter_child_nodes(node):
                visit(child)

        visit(function)
        return total

    result.max_complexity = max((complexity(fn) for fn in functions), default=0)
    return result


def normalize_findings(findings: list[Finding], line_count: int) -> list[Finding]:
    unique = {}
    for finding in findings:
        # Reject invented locations instead of presenting them as valid evidence.
        if finding.line > max(1, line_count):
            continue
        if finding.end_line is not None:
            finding.end_line = min(max(finding.end_line, finding.line), line_count)
        key = (finding.tool, finding.rule, finding.line, finding.title)
        finding.id = hashlib.sha256(repr(key).encode()).hexdigest()[:12]
        unique[key] = finding
    return sorted(
        unique.values(), key=lambda f: (-WEIGHTS[f.severity], f.line, f.title)
    )


def quality_score(findings: list[Finding], metrics: CodeMetrics, analyzed: bool):
    if not analyzed:
        return None, "No analyzer completed; no score is assigned."
    issue_penalty = sum(WEIGHTS[f.severity] for f in findings)
    complexity_penalty = min(15, max(0, (metrics.max_complexity or 0) - 10))
    score = max(0, 100 - issue_penalty - complexity_penalty)
    return score, (
        f"Heuristic: 100 minus {issue_penalty} issue points and {complexity_penalty} complexity points. "
        "Weights: critical 25, high 12, medium 5, low 2, info 1. "
        "Coverage varies by language and available tools. This is not a security guarantee."
    )
