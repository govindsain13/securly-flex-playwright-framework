from __future__ import annotations

from playwright.sync_api import expect

from src.pages.base_page import BaseFlexPage


class TeacherPage(BaseFlexPage):
    """Page Object for Teacher Schedule, Activity Creation, Drafting & Attendance."""

    def open_new_activity(self) -> None:
        self.page.get_by_role("button", name="New activity").click()
        expect(self.page.get_by_role("heading", name="New Activity")).to_be_visible()

    def create_activity(
        self,
        *,
        title: str,
        activity_type: str = "Academic",
        priority: str = "PRIORITY",
        room_id: str = "room-100",
        cap: int = 25,
        allow_autoassign: bool = True,
    ) -> None:
        self.open_new_activity()
        self.page.get_by_label("Title").fill(title)
        self.page.get_by_label("Activity Type").select_option(activity_type)
        self.page.get_by_label("Priority").select_option(priority)
        self.page.get_by_label("Room").select_option(room_id)
        self.page.get_by_label("Activity Cap").fill(str(cap))

        auto_checkbox = self.page.get_by_label("Allow Autoassign")
        if auto_checkbox.is_checked() != allow_autoassign:
            auto_checkbox.set_checked(allow_autoassign)

        self.page.get_by_role("button", name="Create Activity").click()
        expect(self.page.get_by_role("heading", name="My Schedule")).to_be_visible()
        expect(self.page.get_by_text(title, exact=True)).to_be_visible()

    def draft_student_into_activity(self, activity_title: str, student_id: str) -> None:
        card = self.page.locator("div", has_text=activity_title).filter(
            has=self.page.get_by_role("button", name="Draft Student")
        ).last
        card.get_by_role("button", name="Draft Student").click()

        dialog = self.page.get_by_role("dialog", name="Draft Student")
        expect(dialog).to_be_visible()
        dialog.get_by_label("Select Student").select_option(student_id)
        dialog.get_by_role("button", name="Confirm Draft").click()
        expect(dialog).to_be_hidden()

    def open_attendance(self) -> None:
        self.page.get_by_role("button", name="Student attendance").click()
        expect(
            self.page.get_by_role("heading", name="Student Attendance", exact=False)
        ).to_be_visible()

    def mark_student_attendance(self, student_name: str, status_label: str) -> None:
        row = self.page.locator("div", has_text=student_name).filter(
            has=self.page.get_by_role("button", name=status_label, exact=True)
        ).last
        row.get_by_role("button", name=status_label, exact=True).click()
        self.expect_status_message("Attendance marked")

    def search_student(self, query: str) -> None:
        self.page.get_by_role("button", name="Student search").click()
        expect(
            self.page.get_by_role("heading", name="Student Search")
        ).to_be_visible()
        self.page.get_by_role("searchbox", name="Search students by name or SIS ID").fill(
            query
        )
