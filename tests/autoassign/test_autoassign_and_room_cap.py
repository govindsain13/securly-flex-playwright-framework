from __future__ import annotations

import allure
import pytest

from src.utils.flex_client import FlexApiClient

pytestmark = [
    pytest.mark.regression,
    allure.epic("Securly Flex"),
    allure.feature("Scheduling Rules, Autoassign & SIS Import"),
]


@pytest.mark.api
@pytest.mark.destructive
def test_shared_room_capacity_blocks_overflow_across_activities(
    admin_api: FlexApiClient,
) -> None:
    # Room 300 has capacity=5; 2 students are seeded in MAP Testing (act-map-testing).
    # Adding 3 students to act-chatgpt-writing (also in Room 300, cap=4) hits Room Cap 5/5.
    for sid in ("student-105", "student-39", "student-03"):
        res = admin_api.register("act-chatgpt-writing", student_id=sid)
        assert res.status_code == 201

    # Import a neutral 4th student (no Contact Control) to prove shared Room Cap blocks at 5/5.
    imp = admin_api.import_sis_csv(
        "sisId,firstName,lastName,email,gradYear\nSIS-999,Overflow,Student,overflow999@ftm5.com,2027"
    )
    assert imp.status_code == 200
    new_student_id = imp.json()["importedUsers"][0]["id"]

    overflow = admin_api.register("act-chatgpt-writing", student_id=new_student_id)
    assert overflow.status_code == 409
    assert overflow.json()["error"]["code"] == "ROOM_CAP_REACHED"


@pytest.mark.api
@pytest.mark.destructive
def test_autoassign_respects_manual_placements_and_contact_control(
    admin_api: FlexApiClient,
) -> None:
    res = admin_api.run_autoassign()
    assert res.status_code == 200
    body = res.json()
    assert body["placedCount"] == 3
    assert body["stillUnassigned"] == 0

    # Verify manual student-04 registration in Book Club was NOT overwritten
    sched = admin_api.get_schedule().json()
    book_club = next(a for a in sched["activities"] if a["id"] == "act-book-club")
    book_club_students = {r["studentId"]: r["source"] for r in book_club["registrations"]}
    assert book_club_students.get("student-04") == "STUDENT_CHOICE"
    # student-39 has Contact Control with student-04, so must not be in Book Club
    assert "student-39" not in book_club_students


@pytest.mark.api
@pytest.mark.destructive
def test_sis_csv_import_validation_and_deduplication(
    admin_api: FlexApiClient,
) -> None:
    csv_payload = "\n".join(
        [
            "sisId,firstName,lastName,email,gradYear",
            "SIS-301,Maya,Patel,maya301@ftm5.com,2027",
            "SIS-105,Duplicate,Student,student105@ftm5.com,2026",
            "SIS-302,BrokenRow",
        ]
    )
    res = admin_api.import_sis_csv(csv_payload)
    assert res.status_code == 200
    body = res.json()
    assert body["importedCount"] == 1
    assert body["skippedCount"] == 1
    assert len(body["errors"]) == 1
    assert body["errors"][0]["row"] == 4

    bad_header = admin_api.import_sis_csv("wrong,headers\n1,2")
    assert bad_header.status_code == 400
    assert bad_header.json()["error"]["code"] == "MISSING_CSV_HEADER"
