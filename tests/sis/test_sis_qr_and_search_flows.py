from __future__ import annotations

from pathlib import Path

import allure
import pytest
from playwright.sync_api import Page, expect

from src.config.settings import FlexSettings
from src.pages.admin_page import AdminPage
from src.pages.student_page import StudentPage
from src.pages.teacher_page import TeacherPage

pytestmark = [
    pytest.mark.regression,
    allure.epic("Securly Flex"),
    allure.feature("Default Lists, QR Check-In, Search & Delete Confirm"),
]


@pytest.mark.ui
@pytest.mark.e2e
@pytest.mark.destructive
def test_admin_default_activity_list_conflict_resolution(
    admin_page: Page,
    settings: FlexSettings,
) -> None:
    admin = AdminPage(admin_page, settings.base_url)
    admin.goto_home()
    admin.schedule_default_list_with_conflict_resolution(
        "Intervention Day", "Math Priority Day"
    )
    admin.open_dashboard()
    expect(admin_page.get_by_role("cell", name="Math Priority Day")).to_be_visible()


@pytest.mark.ui
@pytest.mark.e2e
@pytest.mark.destructive
def test_student_qr_self_checkin_marks_present_and_updates_attendance(
    student_page: Page,
    admin_page: Page,
    settings: FlexSettings,
) -> None:
    student = StudentPage(student_page, settings.base_url)
    student.goto_home()
    student.join_activity("Book Club")
    student.open_qr_pass_and_checkin()

    admin = AdminPage(admin_page, settings.base_url)
    admin.goto_home()
    admin.open_cut_list()
    expect(admin_page.get_by_role("cell", name="Tate Student105")).to_be_hidden()


@pytest.mark.ui
@pytest.mark.readonly
def test_teacher_student_search_filters_roster_and_attendance(
    teacher_page: Page,
    settings: FlexSettings,
) -> None:
    teacher = TeacherPage(teacher_page, settings.base_url)
    teacher.goto_home()
    teacher.search_student("Brian")
    expect(teacher_page.get_by_role("cell", name="Brian Student02")).to_be_visible()
    expect(teacher_page.get_by_role("cell", name="SIS-002")).to_be_visible()
    expect(teacher_page.get_by_role("cell", name="LATE_UNEXCUSED")).to_be_visible()


@pytest.mark.ui
@pytest.mark.e2e
@pytest.mark.destructive
def test_admin_sis_csv_file_upload_populates_student_search(
    admin_page: Page,
    settings: FlexSettings,
    tmp_path: Path,
) -> None:
    csv_file = tmp_path / "sis_roster.csv"
    csv_file.write_text(
        "sisId,firstName,lastName,email,gradYear\n"
        "SIS-401,Aarav,Sharma,aarav401@ftm5.com,2027\n"
        "SIS-402,Elena,Rostova,elena402@ftm5.com,2028\n",
        encoding="utf-8",
    )

    admin = AdminPage(admin_page, settings.base_url)
    admin.goto_home()
    admin.upload_sis_csv_file(str(csv_file))
    admin.expect_status_message("2 imported, 0 skipped, 0 error(s)")

    teacher_view = TeacherPage(admin_page, settings.base_url)
    teacher_view.search_student("Aarav")
    expect(admin_page.get_by_role("cell", name="Aarav Sharma")).to_be_visible()
    expect(admin_page.get_by_role("cell", name="SIS-401")).to_be_visible()


@pytest.mark.ui
@pytest.mark.e2e
@pytest.mark.destructive
def test_teacher_activities_list_filter_sort_and_delete(
    teacher_page: Page,
    settings: FlexSettings,
) -> None:
    teacher = TeacherPage(teacher_page, settings.base_url)
    teacher.goto_home()
    teacher_page.get_by_role("button", name="Activities list").click()
    expect(teacher_page.get_by_role("heading", name="Activities List")).to_be_visible()

    teacher_page.get_by_label("Filter by Priority").select_option("PRIORITY")
    expect(
        teacher_page.get_by_role("cell", name="Review for Social Studies Test")
    ).to_be_visible()
    expect(teacher_page.get_by_role("cell", name="Book Club")).to_be_hidden()

    teacher_page.get_by_label("Filter by Priority").select_option("ALL")
    teacher_page.get_by_role("button", name="Sort Title A-Z").click()
    expect(teacher_page.get_by_role("button", name="Sort Title Z-A")).to_be_visible()


@pytest.mark.ui
@pytest.mark.e2e
@pytest.mark.destructive
def test_teacher_schedule_card_context_menu_preview_and_remove(
    teacher_page: Page,
    settings: FlexSettings,
) -> None:
    teacher = TeacherPage(teacher_page, settings.base_url)
    teacher.goto_home()

    teacher_page.get_by_role("button", name="Activity menu for Study Hall").click()
    teacher_page.get_by_role("menuitem", name="Preview Activity").click()
    preview = teacher_page.get_by_role("dialog", name="Preview Activity")
    expect(preview).to_be_visible()
    expect(preview.get_by_role("heading", name="Study Hall")).to_be_visible()
    preview.get_by_role("button", name="Close").click()

    teacher_page.get_by_role("button", name="Activity menu for Study Hall").click()
    teacher_page.get_by_role("menuitem", name="Remove from calendar").click()
    confirm = teacher_page.get_by_role("dialog", name="Confirm Delete")
    expect(confirm).to_be_visible()
    confirm.get_by_role("button", name="Confirm Delete").click()
    teacher.expect_status_message('Removed activity "Study Hall"')
    expect(teacher_page.get_by_text("Study Hall", exact=True)).to_be_hidden()


@pytest.mark.ui
@pytest.mark.e2e
@pytest.mark.destructive
def test_delete_confirmation_modal_cancel_preserves_and_confirm_deletes(
    teacher_page: Page,
    settings: FlexSettings,
) -> None:
    teacher = TeacherPage(teacher_page, settings.base_url)
    teacher.goto_home()
    teacher_page.get_by_role("button", name="Activities list").click()

    row = teacher_page.get_by_role("row", name="Study Hall", exact=False)
    row.get_by_role("button", name="Delete").click()

    dialog = teacher_page.get_by_role("dialog", name="Confirm Delete")
    expect(dialog).to_be_visible()
    dialog.get_by_role("button", name="Cancel").click()
    expect(dialog).to_be_hidden()
    expect(teacher_page.get_by_role("cell", name="Study Hall")).to_be_visible()

    row.get_by_role("button", name="Delete").click()
    expect(dialog).to_be_visible()
    dialog.get_by_role("button", name="Confirm Delete").click()
    teacher.expect_status_message('Removed activity "Study Hall"')
    expect(teacher_page.get_by_role("cell", name="Study Hall")).to_be_hidden()


@pytest.mark.ui
@pytest.mark.e2e
@pytest.mark.destructive
def test_info_icon_opens_activity_details_and_long_title_wraps_cleanly(
    teacher_page: Page,
    settings: FlexSettings,
) -> None:
    teacher = TeacherPage(teacher_page, settings.base_url)
    teacher.goto_home()

    # Clicking the (i) info icon opens the Preview Activity modal
    teacher_page.get_by_role("button", name="View details for Senior Graduation Check-In").first.click()
    preview = teacher_page.get_by_role("dialog", name="Preview Activity")
    expect(preview).to_be_visible()
    expect(
        preview.get_by_text("Mandatory graduation credit & cap/gown verification.")
    ).to_be_visible()
    preview.get_by_role("button", name="Close").click()

    # Creating an activity with a long title wraps cleanly without horizontal overflow
    long_title = "Advanced AP Environmental Science & Sustainability Lab Workshop"
    teacher.create_activity(title=long_title, priority="OPEN", cap=15)
    has_overflow = teacher_page.evaluate(
        "() => document.documentElement.scrollWidth > window.innerWidth"
    )
    assert has_overflow is False
