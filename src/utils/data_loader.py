from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from src.config.settings import Environment

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def load_env_dataset(env: Environment) -> dict[str, Any]:
    path = DATA_DIR / f"{env}.json"
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def resolve_account_credentials(
    env: Environment, role_key: str
) -> tuple[str, str, str]:
    """Return (email, password, expected_heading) for the target environment."""
    dataset = load_env_dataset(env)
    account = dataset["accounts"][role_key]
    email: str = account["email"]
    password_env: str = account["passwordEnv"]
    default_pw = "FlexDemo@2026" if env == "local" else ""
    password = os.getenv(password_env, default_pw)
    return email, password, account["expectedHeading"]


def load_login_scenarios() -> list[dict[str, Any]]:
    path = DATA_DIR / "login_scenarios.json"
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)
