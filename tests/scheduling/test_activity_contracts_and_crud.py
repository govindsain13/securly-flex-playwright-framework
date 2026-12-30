from __future__ import annotations

import allure
import pytest
from pydantic import BaseModel

from src.utils.flex_client import FlexApiClient
from src.utils.factories import build_activity_payload

pytestmark = [
    pytest.mark.regression,
    allure.epic("Securly Flex"),
    allure.feature("API Contracts & Activity CRUD"),
]


class FlexPeriodContract(BaseModel):
    id: str
    name: str
    startTime: str
    endTime: str
    cutoffTime: str
    cutoffLocked: bool


class KpisContract(BaseModel):
    associatedStudents: int
    mandatoryAssigned: int
    choiceRegistered: int
    unassignedStudents: int
    openSeatsInAutoassign: int
    cutoffLocked: bool
    cutoffTime: str
    lastAutoassignAt: str | None


class ScheduleResponseContract(BaseModel):
    tenantId: str
    date: str
    schoolName: str
    flexPeriod: FlexPeriodContract
    kpis: KpisContract
    activities: list[dict]


@pytest.mark.api
@pytest.mark.readonly
def test_schedule_response_matches_strict_contract(
    teacher_api: FlexApiClient,
) -> None:
    res = teacher_api.get_schedule()
    assert res.status_code == 200
    parsed = ScheduleResponseContract.model_validate(res.json())
    assert parsed.flexPeriod.name == "Instructional Flex"
    assert len(parsed.activities) >= 1


@pytest.mark.api
@pytest.mark.destructive
def test_activity_full_crud_lifecycle(
    teacher_api: FlexApiClient,
) -> None:
    payload = build_activity_payload(title_prefix="CRUD Lifecycle", activity_cap=12)
    created = teacher_api.create_activity(payload)
    assert created.status_code == 201
    act_id = created.json()["activity"]["id"]

    # Update capacity via PATCH
    patched = teacher_api._client.patch(
        f"/api/activities/{act_id}", json={"activityCap": 20}
    )
    assert patched.status_code == 200
    assert patched.json()["activity"]["activityCap"] == 20

    # Delete and verify removal
    deleted = teacher_api.delete_activity(act_id)
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True

    # Deleting again returns 404
    missing = teacher_api.delete_activity(act_id)
    assert missing.status_code == 404
