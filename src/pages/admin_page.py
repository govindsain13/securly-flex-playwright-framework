from __future__ import annotations

from playwright.sync_api import Download, expect

from src.pages.base_page import BaseFlexPage


class AdminPage(BaseFlexPage):
    """Page Object for Admin Dashboard, Autoassign, Cutoff, Contact Control, Cut List & SIS Import."""

    def open_dashboard(self) -> None:
        self.page.get_by_role("button", name="Dashboard").click()
        expect(self.page.get_by_role("button", name="Run autoassign")).to_be_visible()

    def run_autoassign(self) -> None:
        self.page.get_by_role("button", name="Run autoassign").click()
        self.expect_status_message("Autoassign placed")

    def unassigned_kpi(self) -> str:
        return self.page.get_by_test_id("kpi-unassigned").inner_text().strip()

    def toggle_cutoff_lock(self, lock: bool) -> None:
        btn_name = "Lock Cutoff" if lock else "Unlock Cutoff"
        self.page.get_by_role("button", name=btn_name).click()
        expected = "LOCKED" if lock else "OPEN"
        self.expect_status_message(expected)

    def open_contact_control(self) -> None:
        self.page.get_by_role("button", name="Contact Control").click()
        expect(self.page.get_by_role("heading", name="Contact Control")).to_be_visible()

    def add_contact_control(self, student_a_id: str, student_b_id: str, note: str) -> None:
        self.open_contact_control()
        self.page.get_by_label("Student A").select_option(student_a_id)
        self.page.get_by_label("Student B").select_option(student_b_id)
        self.page.get_by_label("Note").fill(note)
        self.page.get_by_role("button", name="Add Contact Control").click()
        self.expect_status_message("Contact Control rule added")

    def open_cut_list(self) -> None:
        self.page.get_by_role("button", name="Cut List & Export").click()
        expect(self.page.get_by_role("heading", name="Cut List Report")).to_be_visible()

    def download_attendance_csv(self) -> Download:
        with self.page.expect_download() as download_info:
            self.page.get_by_role("link", name="Export CSV").click()
        return download_info.value

    def import_sis_csv(self, csv_text: str) -> None:
        self.page.get_by_role("button", name="SIS Import").click()
        expect(
            self.page.get_by_role("heading", name="SIS Roster CSV Import")
        ).to_be_visible()
        self.page.get_by_label("Or Paste CSV Content", exact=False).fill(csv_text)
        self.page.get_by_role("button", name="Import SIS Students").click()
        self.expect_status_message("SIS Import complete")

    def upload_sis_csv_file(self, file_path: str) -> None:
        self.page.get_by_role("button", name="SIS Import").click()
        expect(
            self.page.get_by_role("heading", name="SIS Roster CSV Import")
        ).to_be_visible()
        self.page.get_by_label("Upload CSV File").set_input_files(file_path)
        self.expect_status_message("SIS Import complete")

    def schedule_default_list_with_conflict_resolution(
        self, template_name: str, chosen_title: str
    ) -> None:
        self.page.get_by_role("button", name="Default activity lists").click()
        expect(
            self.page.get_by_role("heading", name="Default Activity Lists")
        ).to_be_visible()
        card = self.page.locator("div", has_text=template_name).filter(
            has=self.page.get_by_role("button", name="Schedule List")
        ).last
        card.get_by_role("button", name="Schedule List").click()

        dialog = self.page.get_by_role("dialog", name="Schedule Conflicts")
        expect(dialog).to_be_visible()
        for checkbox in dialog.get_by_role("checkbox").all():
            if checkbox.is_checked():
                checkbox.uncheck()
        dialog.get_by_label(chosen_title).check()
        dialog.get_by_role("button", name="Apply schedule").click()
        expect(dialog).to_be_hidden()
        self.expect_status_message("Resolved conflicts")
