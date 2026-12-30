from __future__ import annotations

from pathlib import Path
from typing import Any

import allure
import pytest
from playwright.sync_api import Browser, expect

from src.config.settings import FlexSettings
from src.pages.login_page import LoginPage
from src.utils.data_loader import load_login_scenarios, resolve_account_credentials

pytestmark = [
    allure.epic("Securly Flex"),
    allure.feature("Authentication, Skip Demo & StorageState"),
]


@pytest.mark.ui
@pytest.mark.readonly
@pytest.mark.parametrize("scenario", load_login_scenarios(), ids=lambda s: s["caseId"])
def test_data_driven_login_scenarios(
    browser: Browser,
    settings: FlexSettings,
    tenant_id: str,
    scenario: dict[str, Any],
) -> None:
    email, password, expected_heading = resolve_account_credentials(
        settings.env, scenario["roleKey"]
    )
    email = scenario["overrideEmail"] or email
    password = scenario["overridePassword"] or password

    ctx = browser.new_context(
        viewport={"width": 1280, "height": 800},
        extra_http_headers={"x-tenant-id": tenant_id},
    )
    try:
        page = ctx.new_page()
        login_page = LoginPage(page, settings.base_url)
        login_page.goto()
        login_page.login_with_credentials(email, password)

        if scenario["expectedSuccess"]:
            expect(page.get_by_text(expected_heading).first).to_be_visible()
        else:
            login_page.expect_login_error(scenario["expectedError"])
    finally:
        ctx.close()


@pytest.mark.ui
@pytest.mark.smoke
@pytest.mark.readonly
def test_skip_login_demo_mode_enters_app(
    browser: Browser,
    settings: FlexSettings,
    tenant_id: str,
) -> None:
    ctx = browser.new_context(
        viewport={"width": 1280, "height": 800},
        extra_http_headers={"x-tenant-id": tenant_id},
    )
    try:
        page = ctx.new_page()
        login_page = LoginPage(page, settings.base_url)
        login_page.goto()
        login_page.skip_login_demo_mode()
    finally:
        ctx.close()


@pytest.mark.ui
@pytest.mark.readonly
def test_storage_state_reuse_across_contexts(
    browser: Browser,
    settings: FlexSettings,
    tenant_id: str,
    tmp_path: Path,
) -> None:
    email, password, expected_heading = resolve_account_credentials(
        settings.env, "teacher"
    )
    state_file = tmp_path / "teacher_state.json"

    # Context 1: authenticate once and persist storageState
    ctx1 = browser.new_context(extra_http_headers={"x-tenant-id": tenant_id})
    try:
        p1 = ctx1.new_page()
        login_page = LoginPage(p1, settings.base_url)
        login_page.goto()
        login_page.login_with_credentials(email, password)
        expect(p1.get_by_text(expected_heading).first).to_be_visible()
        ctx1.storage_state(path=str(state_file))
    finally:
        ctx1.close()

    # Context 2: reuse saved cookies without logging in again
    ctx2 = browser.new_context(
        storage_state=str(state_file),
        extra_http_headers={"x-tenant-id": tenant_id},
    )
    try:
        p2 = ctx2.new_page()
        p2.goto(settings.base_url)
        expect(p2.get_by_text(expected_heading).first).to_be_visible()
        expect(p2.get_by_label("Simulate User")).to_have_value("teacher-1")
    finally:
        ctx2.close()
