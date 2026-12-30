from __future__ import annotations

import uuid
from typing import Any


def unique_suffix() -> str:
    return uuid.uuid4().hex[:6]


def build_activity_payload(
    *,
    title_prefix: str = "SDET Session",
    activity_type: str = "Academic",
    priority: str = "PRIORITY",
    room_id: str = "room-100",
    activity_cap: int = 10,
    allow_autoassign: bool = True,
    restricted: bool = False,
    eligible_student_ids: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "title": f"{title_prefix} {unique_suffix()}",
        "description": "Automated test activity created by Playwright/pytest suite.",
        "activityType": activity_type,
        "priority": priority,
        "roomId": room_id,
        "activityCap": activity_cap,
        "allowAutoassign": allow_autoassign,
        "restricted": restricted,
        "eligibleStudentIds": eligible_student_ids or [],
    }
