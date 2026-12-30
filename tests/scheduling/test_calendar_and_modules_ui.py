from __future__ import annotations

import allure
import pytest
from playwright.sync_api import Page, expect

from src.config.settings import FlexSettings
from src.pages.admin_page import AdminPage
from src.pages.teacher_page import TeacherPage

pytestmark = [
    pytest.mark.regression,
    allure.epic("Securly Flex"),
    allure.feature("Calendar Navigation, Contact Control UI & Reports"),
]


@pytest.mark.ui
@pytest.mark.readonly
def test_teacher_calendar_week_navigation_and_view_modes(
    teacher_page: Page,
    settings: FlexSettings,
) -> None:
    teacher = TeacherPage(teacher_page, settings.base_url)
    teacher.goto_home()

    expect(teacher_page.get_by_text("Week 2 Jan 2026")).to_be_visible()
    teacher_page.get_by_role("button", name="Previous week").click()
    expect(teacher_page.get_by_text("Week 1 Jan 2026")).to_be_visible()

    teacher_page.get_by_role("button", name="DAY", exact=True).click()
    expect(teacher_page.get_by_text("WED 7")).to_be_visible()
    expect(teacher_page.get_by_text("MON 5")).to_be_hidden()

    teacher_page.get_by_role("button", name="TODAY", exact=True).click()
    expect(teacher_page.get_by_text("Week 2 Jan 2026")).to_be_visible()
    expect(teacher_page.get_by_text("MON 5")).to_be_visible()


@pytest.mark.ui
@pytest.mark.e2e
@pytest.mark.destructive
def test_admin_contact_control_create_and_confirm_delete_in_ui(
    admin_page: Page,
    settings: FlexSettings,
) -> None:
    admin = AdminPage(admin_page, settings.base_url)
    admin.goto_home()
    admin.add_contact_control("student-01", "student-02", "Keep apart in study hall")

    row = admin_page.get_by_role("row", name="Keep apart in study hall", exact=False)
    expect(row).to_be_visible()
    row.get_by_role("button", name="Delete").click()

    confirm = admin_page.get_by_role("dialog", name="Confirm Delete")
    expect(confirm).to_be_visible()
    confirm.get_by_role("button", name="Confirm Delete").click()
    admin.expect_status_message("Contact Control rule removed")
    expect(row).to_be_hidden()


@pytest.mark.ui
@pytest.mark.readonly
def test_admin_secondary_modules_directory_full_attendance_teachers_and_help(
    admin_page: Page,
    settings: FlexSettings,
) -> None:
    admin = AdminPage(admin_page, settings.base_url)
    admin.goto_home()

    # Full attendance
    admin_page.get_by_role("button", name="Full attendance").click()
    expect(admin_page.get_by_role("heading", name="Full Attendance")).to_be_visible()
    expect(admin_page.get_by_text("REGISTERED 3")).to_be_visible()

    # Directory
    admin_page.get_by_role("button", name="Directory").click()
    expect(admin_page.get_by_role("heading", name="School Flex Directory")).to_be_visible()

    # Teachers accordion -> Teachers list
    admin_page.get_by_role("button", name="Teachers", exact=True).click()
    admin_page.get_by_role("button", name="Teachers list").click()
    expect(admin_page.get_by_role("heading", name="Teachers List")).to_be_visible()
    expect(admin_page.get_by_role("cell", name="Elena Rivera")).to_be_visible()

    # Help accordion -> Videos & Documents
    admin_page.get_by_role("button", name="Help", exact=True).click()
    admin_page.get_by_role("button", name="Videos & Documents").click()
    expect(
        admin_page.get_by_role("heading", name="Securly Flex Training & Documents")
    ).to_be_visible()
