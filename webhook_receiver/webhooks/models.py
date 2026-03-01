from django.db import models

# Create your models here.
class WebhookEvent(models.Model):
    STATUS_CHOICES = [
        ("received", "Received"),
        ("processed", "Processed"),
        ("failed", "Failed"),
    ]

    event_id = models.CharField(max_length=255, unique=True, null=False, blank=False)
    event_type = models.CharField(max_length=255, null=False, blank=False)
    payload = models.JSONField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="received")
    attempts = models.IntegerField(default=0)
    last_error = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "webhook_events"