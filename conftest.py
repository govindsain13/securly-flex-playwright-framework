from __future__ import annotations

import base64
import uuid
from pathlib import Path
from typing import Generator

import allure
import pytest
from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

from src.utils.flex_client import FlexApiClient
from src.config.settings import FlexSettings, load_settings


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--env",
        action="store",
        default=None,
        help="Target environment: local | qa | staging | prod",
    )
    parser.addoption(
        "--base-url",
        action="store",
        default=None,
        help="Override base URL for the target environment",
    )
    parser.addoption(
        "--headed",
        action="store_true",
        default=False,
        help="Run Playwright browsers in headed mode",
    )
    parser.addoption(
        "--browser",
        action="store",
        default="chromium",
        choices=["chromium", "firefox", "webkit"],
        help="Browser engine: chromium | firefox | webkit",
    )


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    settings = load_settings(
        env_override=config.getoption("--env"),
        base_url_override=config.getoption("--base-url"),
    )
    if settings.is_prod:
        skip_destructive = pytest.mark.skip(
            reason="Blocked in --env=prod: destructive tests are never run in production."
        )
        for item in items:
            if "destructive" in item.keywords:
                item.add_marker(skip_destructive)


@pytest.fixture(scope="session")
def settings(pytestconfig: pytest.Config) -> FlexSettings:
    headed = bool(pytestconfig.getoption("--headed"))
    return load_settings(
        env_override=pytestconfig.getoption("--env"),
        base_url_override=pytestconfig.getoption("--base-url"),
        headless_override=False if headed else None,
    )


@pytest.fixture(scope="session")
def playwright_instance() -> Generator[Playwright, None, None]:
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(
    playwright_instance: Playwright,
    settings: FlexSettings,
    pytestconfig: pytest.Config,
) -> Generator[Browser, None, None]:
    browser_name = pytestconfig.getoption("--browser")
    launcher = getattr(playwright_instance, browser_name)
    browser = launcher.launch(headless=settings.headless)
    yield browser
    browser.close()


@pytest.fixture()
def tenant_id(settings: FlexSettings) -> str:
    if settings.is_prod:
        return "default"
    return f"test-{uuid.uuid4().hex[:10]}"


@pytest.fixture()
def api_client(
    settings: FlexSettings, tenant_id: str
) -> Generator[FlexApiClient, None, None]:
    client = FlexApiClient(settings=settings, tenant_id=tenant_id)
    yield client
    client.close()


@pytest.fixture()
def admin_api(api_client: FlexApiClient, settings: FlexSettings) -> FlexApiClient:
    return api_client.as_user(settings.admin_user_id)


@pytest.fixture()
def teacher_api(api_client: FlexApiClient, settings: FlexSettings) -> FlexApiClient:
    return api_client.as_user(settings.teacher_user_id)


@pytest.fixture()
def student_api(api_client: FlexApiClient, settings: FlexSettings) -> FlexApiClient:
    return api_client.as_user(settings.student_user_id)


def _create_role_context(
    browser: Browser,
    settings: FlexSettings,
    tenant_id: str,
    user_id: str,
    request: pytest.FixtureRequest,
    role_name: str,
    viewport: dict[str, int] | None = None,
) -> tuple[BrowserContext, Page]:
    video_tmp_dir = Path("artifacts/videos/tmp")
    video_tmp_dir.mkdir(parents=True, exist_ok=True)
    context = browser.new_context(
        viewport=viewport or {"width": 1366, "height": 860},
        accept_downloads=True,
        record_video_dir=str(video_tmp_dir),
        extra_http_headers={
            "x-tenant-id": tenant_id,
            "x-user-id": user_id,
        },
    )
    context.add_cookies(
        [
            {"name": "flex_tenant_id", "value": tenant_id, "url": settings.base_url},
            {"name": "flex_user_id", "value": user_id, "url": settings.base_url},
        ]
    )
    context.set_default_timeout(settings.timeout_ms)
    context.tracing.start(screenshots=True, snapshots=True, sources=True)
    page = context.new_page()

    active_pages: list[tuple[str, Page]] = getattr(request.node, "_active_pages", [])
    active_pages.append((role_name, page))
    setattr(request.node, "_active_pages", active_pages)
    return context, page


def _finalize_context(
    context: BrowserContext, page: Page, request: pytest.FixtureRequest, role_name: str
) -> None:
    failed = getattr(request.node, "rep_call", None)
    is_failed = failed is not None and failed.failed
    artifacts_dir = Path("artifacts/traces")
    safe_name = request.node.nodeid.replace("/", "_").replace("::", "__")
    if is_failed:
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        trace_path = artifacts_dir / f"{safe_name}__{role_name}.zip"
        context.tracing.stop(path=str(trace_path))
        if trace_path.exists():
            allure.attach.file(
                str(trace_path),
                name=f"{role_name}_playwright_trace",
                extension="zip",
            )
    else:
        context.tracing.stop()

    video = page.video
    context.close()
    if video is not None:
        raw_video = Path(video.path())
        if raw_video.exists():
            if is_failed:
                video_dir = Path("artifacts/videos")
                video_dir.mkdir(parents=True, exist_ok=True)
                dest_video = video_dir / f"{safe_name}__{role_name}.webm"
                raw_video.replace(dest_video)
                allure.attach.file(
                    str(dest_video),
                    name=f"{role_name}_failure_video",
                    attachment_type=allure.attachment_type.WEBM,
                )
            else:
                raw_video.unlink(missing_ok=True)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[None]):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)

    if rep.when == "call" and rep.failed:
        pytest_html = item.config.pluginmanager.getplugin("html")
        extras = list(getattr(rep, "extras", []))
        active_pages: list[tuple[str, Page]] = getattr(item, "_active_pages", [])
        for role_name, page in active_pages:
            try:
                if not page.is_closed():
                    png_bytes = page.screenshot(type="png")
                    allure.attach(
                        png_bytes,
                        name=f"{role_name}_failure_screenshot",
                        attachment_type=allure.attachment_type.PNG,
                    )
                    if pytest_html is not None:
                        b64_img = base64.b64encode(png_bytes).decode("ascii")
                        extras.append(
                            pytest_html.extras.png(b64_img, name=f"{role_name} failure")
                        )
            except Exception:
                pass
        rep.extras = extras


@pytest.fixture()
def admin_page(
    browser: Browser,
    settings: FlexSettings,
    tenant_id: str,
    request: pytest.FixtureRequest,
) -> Generator[Page, None, None]:
    ctx, page = _create_role_context(
        browser, settings, tenant_id, settings.admin_user_id, request, "admin"
    )
    yield page
    _finalize_context(ctx, page, request, "admin")


@pytest.fixture()
def teacher_page(
    browser: Browser,
    settings: FlexSettings,
    tenant_id: str,
    request: pytest.FixtureRequest,
) -> Generator[Page, None, None]:
    ctx, page = _create_role_context(
        browser, settings, tenant_id, settings.teacher_user_id, request, "teacher"
    )
    yield page
    _finalize_context(ctx, page, request, "teacher")


@pytest.fixture()
def student_page(
    browser: Browser,
    settings: FlexSettings,
    tenant_id: str,
    request: pytest.FixtureRequest,
) -> Generator[Page, None, None]:
    ctx, page = _create_role_context(
        browser, settings, tenant_id, settings.student_user_id, request, "student"
    )
    yield page
    _finalize_context(ctx, page, request, "student")


@pytest.fixture()
def mobile_student_page(
    browser: Browser,
    settings: FlexSettings,
    tenant_id: str,
    request: pytest.FixtureRequest,
) -> Generator[Page, None, None]:
    ctx, page = _create_role_context(
        browser,
        settings,
        tenant_id,
        settings.student_user_id,
        request,
        "mobile_student",
        viewport={"width": 390, "height": 844},
    )
    yield page
    _finalize_context(ctx, page, request, "mobile_student")
