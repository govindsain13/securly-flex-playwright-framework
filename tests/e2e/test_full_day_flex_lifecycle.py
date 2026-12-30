from __future__ import annotations

import csv
from pathlib import Path

import allure
import pytest
from playwright.sync_api import Page, expect

from src.config.settings import FlexSettings
from src.pages.admin_page import AdminPage
from src.pages.student_page import StudentPage
from src.pages.teacher_page import TeacherPage
from src.utils.factories import unique_suffix

pytestmark = [
    pytest.mark.regression,
    allure.epic("Securly Flex"),
    allure.feature("Full School-Day End-to-End Lifecycle"),
]


@pytest.mark.e2e
@pytest.mark.ui
@pytest.mark.destructive
def test_full_school_day_flex_lifecycle_end_to_end(
    admin_page: Page,
    teacher_page: Page,
    student_page: Page,
    settings: FlexSettings,
    tmp_path: Path,
) -> None:
    """Full-day Securly Flex lifecycle across Admin, Teacher, and Student contexts."""
    admin = AdminPage(admin_page, settings.base_url)
    teacher = TeacherPage(teacher_page, settings.base_url)
    student = StudentPage(student_page, settings.base_url)

    # 1. Admin imports a new student from SIS CSV and resolves a Default Activity List conflict
    sis_csv = tmp_path / "new_enrollment.csv"
    sis_csv.write_text(
        "sisId,firstName,lastName,email,gradYear\n"
        "SIS-501,Rohan,Mehta,rohan501@ftm5.com,2027\n",
        encoding="utf-8",
    )
    admin.goto_home()
    admin.upload_sis_csv_file(str(sis_csv))
    admin.expect_status_message("1 imported, 0 skipped, 0 error(s)")
    admin.schedule_default_list_with_conflict_resolution(
        "Intervention Day", "Math Priority Day"
    )

    # 2. Teacher creates an intervention session and drafts Tate Student105
    session_title = f"Biology STAAR Prep {unique_suffix()}"
    teacher.goto_home()
    teacher.create_activity(
        title=session_title,
        activity_type="Academic",
        priority="PRIORITY",
        room_id="room-100",
        cap=15,
        allow_autoassign=False,
    )
    teacher.draft_student_into_activity(session_title, settings.student_user_id)

    # 3. Student sees draft, checks notification, marks read, and completes QR Check-In
    student.goto_home()
    student.expect_registered_in(session_title)
    expect(student_page.get_by_test_id("notif-badge")).to_have_text("1")
    student.open_notifications()
    student_page.get_by_role("button", name="Mark all read").click()
    expect(student_page.get_by_test_id("notif-badge")).to_be_hidden()
    student.open_qr_pass_and_checkin()

    # 4. Admin runs Autoassign for remaining unassigned students (including Rohan), locks cutoff, and exports SIS CSV
    admin.open_dashboard()
    admin.run_autoassign()
    assert admin.unassigned_kpi() == "0"
    admin.toggle_cutoff_lock(True)

    admin.open_cut_list()
    expect(admin_page.get_by_role("cell", name="Tate Student105")).to_be_hidden()

    download = admin.download_attendance_csv()
    csv_path = download.path()
    assert csv_path is not None
    with open(csv_path, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    by_sis = {row["SIS ID"]: row for row in rows}
    assert by_sis["SIS-105"]["Activity"] == session_title
    assert by_sis["SIS-105"]["Source"] == "TEACHER_DRAFT"
    assert by_sis["SIS-105"]["Attendance"] == "PRESENT"
    assert by_sis["SIS-501"]["Student Name"] == "Rohan Mehta"
    assert by_sis["SIS-501"]["Source"] == "AUTOASSIGN"
