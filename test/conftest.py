import tempfile
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app
from backend.schemas import ToolStatus
from backend.services.static_analyzer import StaticResult


@pytest.fixture(autouse=True)
def local_temporary_files(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))


@pytest.fixture
def client():
    app = create_app(
        Settings(_env_file=None, database_url="sqlite://", ai_provider="disabled")
    )
    with TestClient(app) as test_client:
        # Real database/API; analyzer behavior is exercised separately with real tools.
        analyzer = Mock()
        analyzer.analyze.return_value = StaticResult(
            [],
            [
                ToolStatus(
                    name="Ruff", status="completed", detail="Test analyzer completed."
                )
            ],
        )
        app.state.reviewer.analyzer = analyzer
        yield test_client
