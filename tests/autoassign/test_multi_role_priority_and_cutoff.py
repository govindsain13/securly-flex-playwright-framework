from __future__ import annotations

import csv
import io

import allure
import pytest
from playwright.sync_api import Page, expect

from src.config.settings import FlexSettings
from src.pages.admin_page import AdminPage
from src.pages.student_page import StudentPage
from src.pages.teacher_page import TeacherPage
from src.utils.factories import build_activity_payload

pytestmark = [
    pytest.mark.regression,
    allure.epic("Securly Flex"),
    allure.feature("Multi-Role Priority, Contact Control & CSV Export"),
]


@pytest.mark.smoke
@pytest.mark.readonly
@pytest.mark.ui
def test_teacher_schedule_smoke(teacher_page: Page, settings: FlexSettings) -> None:
    teacher = TeacherPage(teacher_page, settings.base_url)
    teacher.goto_home()
    expect(teacher_page.get_by_role("heading", name="My Schedule")).to_be_visible()
    expect(teacher_page.get_by_text("Instructional Flex")).to_be_visible()


@pytest.mark.e2e
@pytest.mark.ui
@pytest.mark.destructive
def test_multi_role_teacher_draft_overrides_student_choice_and_sends_notification(
    student_page: Page,
    teacher_page: Page,
    settings: FlexSettings,
) -> None:
    student = StudentPage(student_page, settings.base_url)
    teacher = TeacherPage(teacher_page, settings.base_url)

    # 1. Student joins an OPEN activity
    student.goto_home()
    student.join_activity("Book Club", comment="Looking forward to it!")
    student.expect_registered_in("Book Club")

    # 2. Teacher drafts the same student into a PRIORITY activity in parallel context
    teacher.goto_home()
    teacher.draft_student_into_activity(
        "Review for Social Studies Test", settings.student_user_id
    )
    teacher.expect_status_message("previous lower-priority session replaced")

    # 3. Student reloads: mandatory Priority activity replaced Book Club & cannot be dropped
    student_page.reload()
    student.expect_registered_in("Review for Social Studies Test")
    student_page.get_by_role("button", name="Drop Activity").click()
    student.expect_error_message("Cannot cancel a mandatory activity")

    # 4. Student sees unread notification created by the Teacher draft
    expect(student_page.get_by_test_id("notif-badge")).to_have_text("1")
    student.open_notifications()
    expect(student_page.get_by_text("Schedule Update (Required)")).to_be_visible()


@pytest.mark.e2e
@pytest.mark.ui
@pytest.mark.destructive
def test_contact_control_and_cutoff_lock_enforced_in_ui(
    admin_page: Page,
    settings: FlexSettings,
    browser,
    tenant_id: str,
) -> None:
    # Secondary student (student-39) has Contact Control with student-04 (in Book Club)
    ctx = browser.new_context(
        viewport={"width": 1366, "height": 860},
        extra_http_headers={
            "x-tenant-id": tenant_id,
            "x-user-id": settings.secondary_student_id,
        },
    )
    try:
        sec_page = ctx.new_page()
        sec_student = StudentPage(sec_page, settings.base_url)
        sec_student.goto_home()
        sec_student.join_activity("Book Club")
        sec_student.expect_error_message("Contact Control blocks this placement")

        # Admin locks sign-up cutoff
        admin = AdminPage(admin_page, settings.base_url)
        admin.goto_home()
        admin.toggle_cutoff_lock(True)

        sec_page.reload()
        expect(sec_page.get_by_role("button", name="Join activity")).to_be_disabled()
    finally:
        ctx.close()


@pytest.mark.e2e
@pytest.mark.ui
@pytest.mark.destructive
def test_admin_autoassign_and_cut_list_csv_export(
    admin_page: Page,
    settings: FlexSettings,
) -> None:
    admin = AdminPage(admin_page, settings.base_url)
    admin.goto_home()
    assert admin.unassigned_kpi() == "3"

    admin.run_autoassign()
    assert admin.unassigned_kpi() == "0"

    admin.open_cut_list()
    download = admin.download_attendance_csv()
    csv_path = download.path()
    assert csv_path is not None

    with open(csv_path, encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    assert rows[0] == [
        "Date",
        "SIS ID",
        "Student Name",
        "Grad Year",
        "Activity",
        "Priority",
        "Room",
        "Teacher",
        "Source",
        "Attendance",
    ]
    assert len(rows) == 7  # header + 6 seeded students


@pytest.mark.ui
@pytest.mark.mobile
@pytest.mark.destructive
def test_mobile_student_can_join_activity(
    mobile_student_page: Page,
    teacher_page: Page,
    settings: FlexSettings,
) -> None:
    payload = build_activity_payload(title_prefix="Mobile Club", priority="OPEN")
    teacher = TeacherPage(teacher_page, settings.base_url)
    teacher.goto_home()
    teacher.create_activity(
        title=payload["title"],
        activity_type="Club",
        priority="OPEN",
        cap=10,
    )

    student = StudentPage(mobile_student_page, settings.base_url)
    student.goto_home()
    student.join_activity(payload["title"])
    student.expect_registered_in(payload["title"])
