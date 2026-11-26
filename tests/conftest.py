"""Offline tests never inherit a developer's active Earth Engine project."""

import pytest

from bengaluru_gis.config import PROJECT_ENV


@pytest.fixture(autouse=True)
def no_project_env(monkeypatch):
    monkeypatch.delenv(PROJECT_ENV, raising=False)
