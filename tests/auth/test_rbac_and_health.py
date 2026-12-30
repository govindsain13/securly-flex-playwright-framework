from __future__ import annotations

import allure
import pytest

from src.utils.flex_client import FlexApiClient
from src.config.settings import FlexSettings
from src.utils.factories import build_activity_payload

pytestmark = [
    allure.epic("Securly Flex"),
    allure.feature("Health, RBAC & Multi-Tenant Isolation"),
]


@pytest.mark.smoke
@pytest.mark.readonly
@pytest.mark.api
def test_health_endpoint_contract(api_client: FlexApiClient) -> None:
    res = api_client.health()
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "securly-flex-testbed"


@pytest.mark.api
@pytest.mark.destructive
def test_student_rbac_blocks_admin_and_teacher_endpoints(
    student_api: FlexApiClient,
) -> None:
    assert student_api.create_activity(build_activity_payload()).status_code == 403
    assert student_api.run_autoassign().status_code == 403
    assert student_api.get_contact_controls().status_code == 403
    assert student_api.get_cut_list().status_code == 403
    assert student_api.set_cutoff(True).status_code == 403
    assert student_api.import_sis_csv("sisId,firstName,lastName,email,gradYear\n1,A,B,a@b.com,2026").status_code == 403


@pytest.mark.api
@pytest.mark.destructive
def test_restricted_activity_hidden_and_blocked_for_ineligible_student(
    student_api: FlexApiClient,
) -> None:
    sched = student_api.get_schedule().json()
    titles = [a["title"] for a in sched["activities"]]
    assert "Honors STEM Seminar (Restricted)" not in titles

    res = student_api.register("act-honors-lab")
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "RESTRICTED_ACTIVITY"


@pytest.mark.api
@pytest.mark.destructive
def test_multi_tenant_isolation(
    settings: FlexSettings,
) -> None:
    tenant_a = FlexApiClient(settings, tenant_id="iso-tenant-a", user_id=settings.teacher_user_id)
    tenant_b = FlexApiClient(settings, tenant_id="iso-tenant-b", user_id=settings.teacher_user_id)
    try:
        payload = build_activity_payload(title_prefix="TenantAOnly")
        create_res = tenant_a.create_activity(payload)
        assert create_res.status_code == 201

        titles_b = [a["title"] for a in tenant_b.get_schedule().json()["activities"]]
        assert payload["title"] not in titles_b
    finally:
        tenant_a.close()
        tenant_b.close()
