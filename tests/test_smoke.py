"""Smoke tests: imports, config, provider factory wiring. No network calls."""

from __future__ import annotations

import os

import pytest


def test_package_imports() -> None:
    import trulens_starter
    from trulens_starter import agent, app, config, dashboard, eval, providers, tools  # noqa: F401

    assert trulens_starter.__version__


def test_config_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TRULENS_PROVIDER", raising=False)
    monkeypatch.delenv("TRULENS_DB_URL", raising=False)
    monkeypatch.delenv("TRULENS_DASHBOARD_PORT", raising=False)

    from trulens_starter.config import load_config

    cfg = load_config()
    assert cfg.provider == "openai"
    assert cfg.dashboard_port == 8484
    assert cfg.db_url.startswith("sqlite:///")


def test_unknown_provider_raises() -> None:
    from trulens_starter.providers import get_providers

    with pytest.raises(ValueError, match="Unknown TRULENS_PROVIDER"):
        get_providers("does-not-exist")


def test_openai_provider_constructs(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("trulens.providers.openai")
    pytest.importorskip("langchain_openai")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-dummy")

    from trulens_starter.providers import get_providers

    chat, judge = get_providers("openai")
    assert chat is not None
    assert judge is not None


def test_tools_registered() -> None:
    from trulens_starter.tools import TOOLS, calculator, web_search

    names = {t.name for t in TOOLS}
    assert {calculator.name, web_search.name} <= names


def test_calculator_works() -> None:
    from trulens_starter.tools import calculator

    assert calculator.invoke({"expression": "2 + 2"}) == "4"


def test_web_search_guards_missing_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    from trulens_starter.tools import web_search

    assert "TAVILY_API_KEY" in web_search.invoke({"query": "anything"})
