from webhooks.models import WebhookEvent

FAIL_ERROR_MESSAGE = "Processing failed: event_type contains 'fail'"


def process_webhook_event(event: WebhookEvent, force_success: bool = False) -> None:
    """Process a webhook event: increment attempts and set status/last_error.
    force_success: if True (e.g. from retry request body), processing succeeds regardless of event_type.
    """
    event.attempts += 1
    payload = event.payload
    from_request = force_success
    from_payload = isinstance(payload, dict) and payload.get("force_success") is True
    if from_request or from_payload:
        event.status = "processed"
    elif "fail" in event.event_type:
        event.status = "failed"
        event.last_error = FAIL_ERROR_MESSAGE
    else:
        event.status = "processed"
    event.save()
