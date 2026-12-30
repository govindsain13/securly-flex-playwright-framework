from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import allure
import pytest

from src.utils.flex_client import FlexApiClient
from src.config.settings import FlexSettings
from src.utils.factories import build_activity_payload

pytestmark = [
    allure.epic("Securly Flex"),
    allure.feature("Concurrent Registration Race Conditions"),
]


@pytest.mark.concurrency
@pytest.mark.api
@pytest.mark.destructive
def test_concurrent_registrations_never_overbook_last_seat(
    settings: FlexSettings,
    teacher_api: FlexApiClient,
    tenant_id: str,
) -> None:
    payload = build_activity_payload(
        title_prefix="LastSeatRace",
        priority="OPEN",
        room_id="room-100",
        activity_cap=1,
        allow_autoassign=False,
    )
    create_res = teacher_api.create_activity(payload)
    assert create_res.status_code == 201
    activity_id = create_res.json()["activity"]["id"]

    contenders = ["student-105", "student-03", "student-39"]

    def attempt_join(student_id: str) -> int:
        client = FlexApiClient(settings, tenant_id=tenant_id, user_id=student_id)
        try:
            return client.register(activity_id).status_code
        finally:
            client.close()

    with ThreadPoolExecutor(max_workers=len(contenders)) as pool:
        statuses = list(pool.map(attempt_join, contenders))

    assert statuses.count(201) == 1
    assert statuses.count(409) == len(contenders) - 1
