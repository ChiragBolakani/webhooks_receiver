from django.urls import path

from webhooks import views

urlpatterns = [
    path("", views.WebhookViewSet.as_view({"get": "list", "post": "create"}), name="webhook-list-create"),
    path("<str:event_id>/retry/", views.WebhookViewSet.as_view({"post": "retry"}), name="webhook-retry"),
]
