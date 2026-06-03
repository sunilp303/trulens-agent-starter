"""Load .env and expose typed config to the rest of the package."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    provider: str
    chat_model: str | None
    judge_model: str | None
    db_url: str
    dashboard_port: int
    tavily_api_key: str | None

    @property
    def app_version(self) -> str:
        return f"{self.provider}:{self.chat_model or 'default'}"


def load_config() -> Config:
    provider = os.environ.get("TRULENS_PROVIDER", "openai").strip().lower()
    return Config(
        provider=provider,
        chat_model=os.environ.get("TRULENS_CHAT_MODEL") or None,
        judge_model=os.environ.get("TRULENS_JUDGE_MODEL") or None,
        db_url=os.environ.get("TRULENS_DB_URL", "sqlite:///./data/trulens.sqlite"),
        dashboard_port=int(os.environ.get("TRULENS_DASHBOARD_PORT", "8484")),
        tavily_api_key=os.environ.get("TAVILY_API_KEY") or None,
    )
