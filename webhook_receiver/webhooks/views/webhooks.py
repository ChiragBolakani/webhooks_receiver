from django.db import IntegrityError
from rest_framework import status
from rest_framework.mixins import CreateModelMixin, ListModelMixin
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from webhooks.models import WebhookEvent
from webhooks.serializers.webhook_serializer import WebhookSerializer
from webhooks.services import process_webhook_event


def error_response(message: str, errors: dict, status_code: int) -> Response:
    """Return a consistent error response in the same format as hrms_lite."""
    return Response({"message": message, "errors": errors}, status=status_code)


class WebhookViewSet(ListModelMixin, CreateModelMixin, GenericViewSet):
    """
    GET: list events (DRF pagination, optional status filter).
    POST: receive webhook (idempotent).
    POST <event_id>/retry/: retry processing for a failed (or received) event.
    """

    serializer_class = WebhookSerializer
    queryset = WebhookEvent.objects.all()

    def get_queryset(self):
        queryset = super().get_queryset().order_by("-created_at")
        status_filter = self.request.query_params.get("status", "").strip()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset

    def create(self, request, *args, **kwargs):
        event_id = request.data.get("event_id") if isinstance(request.data, dict) else None
        if event_id is not None and WebhookEvent.objects.filter(event_id=event_id).exists():
            return Response({"message": "Duplicate ignored"}, status=status.HTTP_200_OK)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            event = serializer.save()
        except IntegrityError:
            return Response(
                {"message": "Duplicate ignored"},
                status=status.HTTP_200_OK,
            )

        process_webhook_event(event)
        event.refresh_from_db()
        headers = self.get_success_headers(serializer.data)
        return Response(
            WebhookSerializer(event).data,
            status=status.HTTP_201_CREATED,
        )


    def retry(self, request, event_id=None):
        """POST: retry processing for a failed (or received) event."""
        try:
            event = WebhookEvent.objects.get(event_id=event_id)
        except WebhookEvent.DoesNotExist:
            return error_response(
                "Not found",
                {"event_id": ["Not found."]},
                status.HTTP_404_NOT_FOUND,
            )

        if event.status == "processed":
            return Response(
                {"message": "Event already processed"},
                status.HTTP_200_OK,
            )

        payload = request.data.get("payload") if isinstance(request.data, dict) else None
        force_success = isinstance(payload, dict) and payload.get("force_success") is True
        process_webhook_event(event, force_success=force_success)
        event.refresh_from_db()
        return Response(WebhookSerializer(event).data, status=status.HTTP_200_OK)
