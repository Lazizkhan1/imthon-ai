from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from .models import Notification
from .serializers import NotificationSerializer

from rest_framework_simplejwt.authentication import JWTAuthentication


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Notification API - Read Only (GET only)
    """

    authentication_classes = [JWTAuthentication]
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # You can add custom filtering if needed
        return Notification.objects.all()
