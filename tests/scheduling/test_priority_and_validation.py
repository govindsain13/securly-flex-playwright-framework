from __future__ import annotations

import allure
import pytest

from src.utils.flex_client import FlexApiClient
from src.utils.factories import build_activity_payload

pytestmark = [
    pytest.mark.regression,
    allure.epic("Securly Flex"),
    allure.feature("Priority Hierarchy & Input Validation"),
]


@pytest.mark.api
@pytest.mark.destructive
def test_teacher_cannot_create_admin_required_activity(
    teacher_api: FlexApiClient,
) -> None:
    payload = build_activity_payload(
        title_prefix="Unauthorized Admin Req",
        priority="ADMIN_REQUIRED",
    )
    res = teacher_api.create_activity(payload)
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.api
@pytest.mark.destructive
def test_student_in_mandatory_activity_cannot_switch_to_open_choice(
    api_client: FlexApiClient,
) -> None:
    # student-01 is seeded in act-map-testing (REQUIRED)
    nathan_api = api_client.as_user("student-01")
    res = nathan_api.register("act-book-club")
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "PRIORITY_LOCKED"


@pytest.mark.api
@pytest.mark.destructive
def test_teacher_draft_cannot_override_admin_required_placement(
    admin_api: FlexApiClient,
    teacher_api: FlexApiClient,
) -> None:
    # Admin places student-105 into ADMIN_REQUIRED activity
    res_admin = admin_api.register("act-admin-assembly", student_id="student-105")
    assert res_admin.status_code == 201

    # Teacher tries to draft student-105 into lower-priority PRIORITY activity
    res_teacher = teacher_api.register("act-ss-review", student_id="student-105")
    assert res_teacher.status_code == 409
    assert res_teacher.json()["error"]["code"] == "LOWER_PRIORITY_OVERRIDE_DENIED"


@pytest.mark.api
@pytest.mark.destructive
def test_duplicate_registration_in_same_activity_returns_409(
    api_client: FlexApiClient,
) -> None:
    # student-04 is already seeded in act-book-club
    kim_api = api_client.as_user("student-04")
    res = kim_api.register("act-book-club")
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "ALREADY_REGISTERED"


@pytest.mark.api
@pytest.mark.readonly
@pytest.mark.parametrize(
    "bad_payload",
    [
        {"title": "A", "activityType": "Academic", "priority": "OPEN", "roomId": "room-100", "activityCap": 10},
        {"title": "Zero Cap Session", "activityType": "Academic", "priority": "OPEN", "roomId": "room-100", "activityCap": 0},
    ],
    ids=["title_too_short", "zero_activity_cap"],
)
def test_invalid_activity_payload_returns_400_validation_error(
    teacher_api: FlexApiClient,
    bad_payload: dict,
) -> None:
    res = teacher_api.create_activity(bad_payload)
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"
