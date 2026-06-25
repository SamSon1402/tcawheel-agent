"""Runtime configuration, loaded from environment."""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    model: str = os.getenv("TCAWHEEL_MODEL", "claude-sonnet-4-6")
    transport: str = os.getenv("TCAWHEEL_TRANSPORT", "stdio")
    port: int = int(os.getenv("TCAWHEEL_PORT", "8080"))

    # INTEGRATION: real feeds
    unity_bus_url: str = os.getenv("UNITY_BUS_URL", "")
    tca_store_dsn: str = os.getenv("TCA_STORE_DSN", "")


settings = Settings()
