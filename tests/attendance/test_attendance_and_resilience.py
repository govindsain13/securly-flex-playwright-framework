from __future__ import annotations

import allure
import pytest
from playwright.sync_api import Page, Route, expect

from src.utils.flex_client import FlexApiClient
from src.config.settings import FlexSettings
from src.pages.admin_page import AdminPage
from src.pages.student_page import StudentPage
from src.pages.teacher_page import TeacherPage
from src.utils.factories import build_activity_payload

pytestmark = [
    pytest.mark.regression,
    allure.epic("Securly Flex"),
    allure.feature("Attendance, Cut List & Fault Resilience"),
]


@pytest.mark.ui
@pytest.mark.readonly
def test_autoassign_server_error_shows_alert_to_admin(
    admin_page: Page,
    settings: FlexSettings,
) -> None:
    def fail_autoassign(route: Route) -> None:
        route.fulfill(
            status=500,
            content_type="application/json",
            body='{"error":{"code":"AUTOASSIGN_FAILED","message":"Autoassign service unavailable"}}',
        )

    admin_page.route("**/api/autoassign/run**", fail_autoassign)
    admin = AdminPage(admin_page, settings.base_url)
    admin.goto_home()
    admin_page.get_by_role("button", name="Run autoassign").click()
    admin.expect_error_message("Autoassign service unavailable")


@pytest.mark.ui
@pytest.mark.e2e
@pytest.mark.destructive
def test_student_registration_persists_activity_selection(
    student_page: Page,
    settings: FlexSettings,
) -> None:
    student = StudentPage(student_page, settings.base_url)
    student.goto_home()

    with student_page.expect_response(
        lambda r: "/api/registrations" in r.url and r.request.method == "POST"
    ) as resp_info:
        student.join_activity("Study Hall", comment="Independent math review")

    response = resp_info.value
    assert response.status == 201
    assert response.json()["registration"]["activityId"] == "act-study-hall"
    student.expect_registered_in("Study Hall")


@pytest.mark.ui
@pytest.mark.e2e
@pytest.mark.destructive
def test_api_seeded_activity_and_contact_control_cleanup(
    admin_api: FlexApiClient,
    teacher_api: FlexApiClient,
    student_page: Page,
    settings: FlexSettings,
) -> None:
    payload = build_activity_payload(
        title_prefix="Choir Rehearsal",
        activity_type="Club",
        priority="OPEN",
        activity_cap=10,
    )
    act_res = teacher_api.create_activity(payload)
    assert act_res.status_code == 201
    act_id = act_res.json()["activity"]["id"]

    cc_res = admin_api.create_contact_control(
        settings.student_user_id, "student-03", "Keep separated during Flex"
    )
    assert cc_res.status_code == 201
    cc_id = cc_res.json()["rule"]["id"]

    try:
        student = StudentPage(student_page, settings.base_url)
        student.goto_home()
        student.join_activity(payload["title"])
        student.expect_registered_in(payload["title"])
    finally:
        teacher_api.delete_activity(act_id)
        admin_api.delete_contact_control(cc_id)


@pytest.mark.ui
@pytest.mark.e2e
@pytest.mark.destructive
def test_teacher_marking_present_clears_student_from_cut_list(
    teacher_page: Page,
    admin_page: Page,
    settings: FlexSettings,
) -> None:
    admin = AdminPage(admin_page, settings.base_url)
    admin.goto_home()
    admin.open_cut_list()
    expect(admin_page.get_by_role("cell", name="Kimberly Student04")).to_be_visible()

    teacher = TeacherPage(teacher_page, settings.base_url)
    teacher.goto_home()
    teacher.open_attendance()
    teacher.mark_student_attendance("Kimberly Student04", "PRESENT")

    admin_page.reload()
    admin.open_cut_list()
    expect(admin_page.get_by_role("cell", name="Kimberly Student04")).to_be_hidden()
