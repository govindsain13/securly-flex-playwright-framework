from __future__ import annotations

from typing import Any

import httpx

from src.config.settings import FlexSettings


class FlexApiClient:
    """Typed REST API client for Securly Flex with tenant & role isolation."""

    def __init__(
        self,
        settings: FlexSettings,
        tenant_id: str,
        user_id: str | None = None,
    ) -> None:
        self.settings = settings
        self.tenant_id = tenant_id
        self.user_id = user_id or settings.teacher_user_id
        self._client = httpx.Client(
            base_url=settings.base_url,
            timeout=15.0,
            headers=self._build_headers(self.user_id),
        )

    def _build_headers(self, user_id: str) -> dict[str, str]:
        return {
            "x-tenant-id": self.tenant_id,
            "x-user-id": user_id,
        }

    def as_user(self, user_id: str) -> "FlexApiClient":
        """Return a lightweight client bound to the same tenant as another role/user."""
        return FlexApiClient(self.settings, tenant_id=self.tenant_id, user_id=user_id)

    def close(self) -> None:
        self._client.close()

    def health(self) -> httpx.Response:
        return self._client.get("/api/health")

    def me(self) -> httpx.Response:
        return self._client.get("/api/auth/me")

    def get_schedule(self, date: str = "2026-01-07") -> httpx.Response:
        return self._client.get("/api/schedule", params={"date": date})

    def create_activity(self, payload: dict[str, Any]) -> httpx.Response:
        return self._client.post("/api/activities", json=payload)

    def delete_activity(self, activity_id: str) -> httpx.Response:
        return self._client.delete(f"/api/activities/{activity_id}")

    def register(
        self,
        activity_id: str,
        student_id: str | None = None,
        comment: str | None = None,
    ) -> httpx.Response:
        body: dict[str, Any] = {"activityId": activity_id}
        if student_id is not None:
            body["studentId"] = student_id
        if comment is not None:
            body["comment"] = comment
        return self._client.post("/api/registrations", json=body)

    def cancel_registration(self, registration_id: str) -> httpx.Response:
        return self._client.delete(f"/api/registrations/{registration_id}")

    def run_autoassign(self, date: str = "2026-01-07") -> httpx.Response:
        return self._client.post("/api/autoassign/run", params={"date": date})

    def set_cutoff(self, cutoff_locked: bool, cutoff_time: str | None = None) -> httpx.Response:
        body: dict[str, Any] = {"cutoffLocked": cutoff_locked}
        if cutoff_time is not None:
            body["cutoffTime"] = cutoff_time
        return self._client.post("/api/settings/cutoff", json=body)

    def get_contact_controls(self) -> httpx.Response:
        return self._client.get("/api/contact-control")

    def create_contact_control(
        self, student_a_id: str, student_b_id: str, note: str
    ) -> httpx.Response:
        return self._client.post(
            "/api/contact-control",
            json={"studentAId": student_a_id, "studentBId": student_b_id, "note": note},
        )

    def delete_contact_control(self, rule_id: str) -> httpx.Response:
        return self._client.delete(f"/api/contact-control/{rule_id}")

    def mark_attendance(self, registration_id: str, status: str) -> httpx.Response:
        return self._client.post(
            "/api/attendance",
            json={"registrationId": registration_id, "status": status},
        )

    def get_cut_list(self, date: str = "2026-01-07") -> httpx.Response:
        return self._client.get("/api/reports/cut-list", params={"date": date})

    def export_csv(self, date: str = "2026-01-07") -> httpx.Response:
        return self._client.get("/api/reports/export", params={"date": date})

    def import_sis_csv(self, csv_text: str) -> httpx.Response:
        return self._client.post("/api/sis/import", json={"csv": csv_text})

    def get_notifications(self) -> httpx.Response:
        return self._client.get("/api/notifications")

    def mark_notifications_read(self) -> httpx.Response:
        return self._client.post("/api/notifications")

    def reset_tenant(self) -> httpx.Response:
        if self.settings.is_prod:
            raise RuntimeError("Safety block: reset_tenant() is forbidden when env=prod.")
        return self._client.post("/api/reset")
