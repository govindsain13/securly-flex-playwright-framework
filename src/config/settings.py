from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal

Environment = Literal["local", "qa", "staging", "prod"]

ENV_DEFAULT_URLS: dict[Environment, str] = {
    "local": "http://localhost:3000",
    "qa": "https://qa-flex.securly.example.com",
    "staging": "https://staging-flex.securly.example.com",
    "prod": "https://web-ten-psi-j8u5vy6kqh.vercel.app",
}


@dataclass(frozen=True)
class FlexSettings:
    """Environment-agnostic configuration for local, QA, staging, and prod runs."""

    env: Environment
    base_url: str
    headless: bool
    timeout_ms: int
    admin_user_id: str
    teacher_user_id: str
    student_user_id: str
    secondary_student_id: str

    @property
    def is_prod(self) -> bool:
        return self.env == "prod"

    @property
    def allow_destructive(self) -> bool:
        if self.is_prod:
            return False
        return os.getenv("FLEX_ALLOW_DESTRUCTIVE", "true").lower() == "true"


def load_settings(
    env_override: str | None = None,
    base_url_override: str | None = None,
    headless_override: bool | None = None,
) -> FlexSettings:
    raw_env = (env_override or os.getenv("FLEX_ENV", "local")).lower()
    if raw_env not in ENV_DEFAULT_URLS:
        raise ValueError(f"Unsupported FLEX_ENV: {raw_env}")
    env: Environment = raw_env  # type: ignore[assignment]

    base_url = (
        base_url_override
        or os.getenv("FLEX_BASE_URL")
        or ENV_DEFAULT_URLS[env]
    ).rstrip("/")

    headless = (
        headless_override
        if headless_override is not None
        else os.getenv("FLEX_HEADLESS", "true").lower() == "true"
    )

    return FlexSettings(
        env=env,
        base_url=base_url,
        headless=headless,
        timeout_ms=int(os.getenv("FLEX_TIMEOUT_MS", "10000")),
        admin_user_id=os.getenv("FLEX_ADMIN_USER", "admin-1"),
        teacher_user_id=os.getenv("FLEX_TEACHER_USER", "teacher-1"),
        student_user_id=os.getenv("FLEX_STUDENT_USER", "student-105"),
        secondary_student_id=os.getenv("FLEX_SECONDARY_STUDENT", "student-39"),
    )
