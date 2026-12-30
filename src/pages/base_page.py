from __future__ import annotations

from playwright.sync_api import Locator, Page, expect


class BaseFlexPage:
    """Shared navigation, role simulation, and alert assertions for Securly Flex."""

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url

    def goto_home(self) -> None:
        self.page.goto(self.base_url)
        expect(self.page.get_by_label("Simulate User")).to_be_visible()

    def switch_user(self, user_id: str) -> None:
        self.page.get_by_label("Simulate User").select_option(user_id)

    def alert_banner(self) -> Locator:
        return self.page.get_by_role("alert").first

    def status_banner(self) -> Locator:
        return self.page.get_by_role("status").first

    def expect_error_message(self, substring: str) -> None:
        expect(
            self.page.get_by_role("alert").filter(has_text=substring)
        ).to_be_visible()

    def expect_status_message(self, substring: str) -> None:
        expect(
            self.page.get_by_role("status").filter(has_text=substring)
        ).to_be_visible()
