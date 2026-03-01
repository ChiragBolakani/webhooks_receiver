import pytest
from rest_framework.test import APIClient

from webhooks.models import WebhookEvent


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_idempotency_no_duplicates(api_client):
    """POST same event_id twice: second response is 200 'Duplicate ignored'; only one row in DB."""
    payload = {
        "event_id": "evt-001",
        "event_type": "order.created",
        "payload": {"order_id": "123"},
    }
    r1 = api_client.post("/webhooks/", payload, format="json")
    assert r1.status_code == 201
    r2 = api_client.post("/webhooks/", payload, format="json")
    assert r2.status_code == 200
    assert "Duplicate ignored" in r2.data.get("message", "")
    assert WebhookEvent.objects.filter(event_id="evt-001").count() == 1


@pytest.mark.django_db
def test_successful_processing(api_client):
    """POST event with event_type not containing 'fail': 201, status processed, attempts == 1."""
    payload = {
        "event_id": "evt-success",
        "event_type": "order.created",
        "payload": {"order_id": "456"},
    }
    r = api_client.post("/webhooks/", payload, format="json")
    assert r.status_code == 201
    assert r.data["status"] == "processed"
    assert r.data["attempts"] == 1
    assert r.data["event_id"] == "evt-success"


@pytest.mark.django_db
def test_failed_processing(api_client):
    """POST event with event_type containing 'fail': 201, status failed, last_error set, attempts == 1."""
    payload = {
        "event_id": "evt-fail",
        "event_type": "order.fail",
        "payload": {},
    }
    r = api_client.post("/webhooks/", payload, format="json")
    assert r.status_code == 201
    assert r.data["status"] == "failed"
    assert r.data["attempts"] == 1
    assert r.data["last_error"] is not None
    assert "fail" in r.data["last_error"].lower()


@pytest.mark.django_db
def test_retry_with_force_success(api_client):
    """Create failed event, set payload.force_success in DB, retry -> status processed."""
    event = WebhookEvent.objects.create(
        event_id="evt-retry",
        event_type="something.fail",
        payload={"force_success": True},
        status="failed",
        attempts=1,
        last_error="Previous error",
    )
    r = api_client.post(f"/webhooks/{event.event_id}/retry/", {}, format="json")
    assert r.status_code == 200
    assert r.data["status"] == "processed"
    assert r.data["attempts"] == 2
    event.refresh_from_db()
    assert event.status == "processed"


@pytest.mark.django_db
def test_retry_with_force_success_in_request_body(api_client):
    """Create failed event, send payload.force_success in retry request body -> status processed."""
    event = WebhookEvent.objects.create(
        event_id="evt-retry-body",
        event_type="something.fail",
        payload={},
        status="failed",
        attempts=1,
        last_error="Previous error",
    )
    r = api_client.post(
        f"/webhooks/{event.event_id}/retry/",
        {"payload": {"force_success": True}},
        format="json",
    )
    assert r.status_code == 200
    assert r.data["status"] == "processed"
    assert r.data["attempts"] == 2
    event.refresh_from_db()
    assert event.status == "processed"


@pytest.mark.django_db
def test_retry_not_found_returns_404(api_client):
    """POST retry for non-existent event_id returns 404."""
    r = api_client.post("/webhooks/nonexistent-id/retry/", {}, format="json")
    assert r.status_code == 404


@pytest.mark.django_db
def test_retry_already_processed_returns_message(api_client):
    """POST retry for already processed event returns 200 with 'already processed' message."""
    event = WebhookEvent.objects.create(
        event_id="evt-done",
        event_type="order.created",
        payload={},
        status="processed",
        attempts=1,
    )
    r = api_client.post(f"/webhooks/{event.event_id}/retry/", {}, format="json")
    assert r.status_code == 200
    assert "already processed" in r.data.get("message", "").lower()


@pytest.mark.django_db
def test_validation_error_returns_message_and_errors(api_client):
    """POST with invalid data returns 400 with message and errors (hrms_lite format)."""
    r = api_client.post(
        "/webhooks/",
        {"event_id": "", "event_type": "x", "payload": {}},
        format="json",
    )
    assert r.status_code == 400
    assert "message" in r.data
    assert "errors" in r.data
    assert "event_id" in r.data["errors"]


@pytest.mark.django_db
def test_get_webhooks_list_pagination_and_status_filter(api_client):
    """GET /webhooks with status filter and limit/offset returns paginated results."""
    WebhookEvent.objects.create(
        event_id="e1",
        event_type="a",
        payload={},
        status="processed",
        attempts=1,
    )
    WebhookEvent.objects.create(
        event_id="e2",
        event_type="b",
        payload={},
        status="failed",
        attempts=1,
    )
    r = api_client.get("/webhooks/?status=processed&limit=1&offset=0")
    assert r.status_code == 200
    assert r.data["count"] == 1
    assert len(r.data["results"]) == 1
    assert r.data["results"][0]["status"] == "processed"
