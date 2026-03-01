from rest_framework.pagination import LimitOffsetPagination

class WebhookLimitOffsetPagination(LimitOffsetPagination):
    default_limit = 10
    max_limit = 100