import pytest


@pytest.fixture(autouse=True)
def default_text_transport_to_legacy_auto(monkeypatch):
    """Keep legacy routing tests independent from the deployment's local .env."""

    monkeypatch.setenv("TEXT_MODEL_TRANSPORT", "auto")
