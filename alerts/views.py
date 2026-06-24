from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from .models import AlertRule, Alert
from .serializers import AlertRuleSerializer, AlertSerializer
from accounts.permissions import IsEngineerOrReadOnly, IsOperatorOrReadOnly

class AlertRuleViewSet(viewsets.ModelViewSet):
    """
    API endpoint to manage alert rules.
    Engineers and Admins can modify rules. Operators and Viewers can read rules.
    """
    queryset = AlertRule.objects.all().order_by('-id')
    serializer_class = AlertRuleSerializer
    permission_classes = [IsEngineerOrReadOnly]


class AlertViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoint to view triggered alerts.
    Provides custom actions to Acknowledge or Resolve alerts.
    """
    queryset = Alert.objects.all().order_by('-triggered_at')
    serializer_class = AlertSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=True, methods=['post'], permission_classes=[IsOperatorOrReadOnly])
    def acknowledge(self, request, pk=None):
        """
        Acknowledge an active alert.
        """
        alert = self.get_object()
        if alert.status != Alert.Status.ACTIVE:
            return Response(
                {"detail": "Only active alerts can be acknowledged."},
                status=status.HTTP_400_BAD_REQUEST
            )
        alert.status = Alert.Status.ACKNOWLEDGED
        alert.acknowledged_at = timezone.now()
        alert.acknowledged_by = request.user
        alert.save()
        return Response(AlertSerializer(alert).data)

    @action(detail=True, methods=['post'], permission_classes=[IsOperatorOrReadOnly])
    def resolve(self, request, pk=None):
        """
        Resolve an alert.
        """
        alert = self.get_object()
        if alert.status == Alert.Status.RESOLVED:
            return Response(
                {"detail": "Alert is already resolved."},
                status=status.HTTP_400_BAD_REQUEST
            )
        alert.status = Alert.Status.RESOLVED
        alert.resolved_at = timezone.now()
        alert.save()
        return Response(AlertSerializer(alert).data)
