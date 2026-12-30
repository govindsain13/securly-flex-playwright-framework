from __future__ import annotations

from playwright.sync_api import Page, expect


class LoginPage:
    """Page Object for Securly Flex Sign In and Demo Skip Mode."""

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url

    def goto(self) -> None:
        self.page.goto(f"{self.base_url}/login")
        expect(
            self.page.get_by_role("heading", name="Sign in to Securly Flex")
        ).to_be_visible()

    def login_with_credentials(self, email: str, password: str) -> None:
        self.page.get_by_label("Email").fill(email)
        self.page.get_by_label("Password").fill(password)
        self.page.get_by_role("button", name="Sign In").click()

    def skip_login_demo_mode(self) -> None:
        self.page.get_by_role("button", name="Skip Login (Enter Demo Mode)").click()
        expect(self.page.get_by_role("heading", name="My Schedule")).to_be_visible()

    def expect_login_error(self, message: str) -> None:
        expect(
            self.page.get_by_role("alert").filter(has_text=message)
        ).to_be_visible()
