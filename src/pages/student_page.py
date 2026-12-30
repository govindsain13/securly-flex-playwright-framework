from __future__ import annotations

from playwright.sync_api import expect

from src.pages.base_page import BaseFlexPage


class StudentPage(BaseFlexPage):
    """Page Object for Student My Schedule, Join Activity Modal, Notifications & Cutoff."""

    def open_join_modal(self) -> None:
        self.page.get_by_role("button", name="Join activity").click()
        expect(self.page.get_by_role("dialog", name="Join activity")).to_be_visible()

    def join_activity(self, activity_title: str, comment: str = "") -> None:
        self.open_join_modal()
        dialog = self.page.get_by_role("dialog", name="Join activity")
        dialog.get_by_role("searchbox", name="Search activities").fill(activity_title)
        dialog.get_by_role("button", name=activity_title, exact=False).first.click()

        if comment:
            dialog.get_by_label("Leave comment (Optional)").fill(comment)

        dialog.get_by_role("button", name="Join this Activity").click()

    def expect_registered_in(self, activity_title: str) -> None:
        expect(self.page.get_by_role("heading", name=activity_title)).to_be_visible()

    def drop_current_activity(self) -> None:
        self.page.get_by_role("button", name="Drop Activity").click()
        self.expect_status_message("Registration cancelled")

    def open_notifications(self) -> None:
        self.page.get_by_role("button", name="Notifications").click()
        expect(
            self.page.get_by_role("region", name="Notifications Panel")
        ).to_be_visible()

    def open_qr_pass_and_checkin(self) -> None:
        self.page.get_by_role("button", name="QR").click()
        expect(
            self.page.get_by_role("region", name="Student QR Pass")
        ).to_be_visible()
        self.page.get_by_role("button", name="Simulate QR Check-In").click()
        self.expect_status_message("QR Check-In recorded as PRESENT")
