from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from sensors.models import Sensor
from telemetry.models import TelemetryReading
from alerts.models import Alert

class SystemStatusMetricsView(APIView):
    """
    API endpoint that aggregates statistics across the IoT platform.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        total_sensors = Sensor.objects.count()
        active_sensors = Sensor.objects.filter(status=Sensor.Status.ACTIVE).count()
        total_readings = TelemetryReading.objects.count()
        active_alerts = Alert.objects.filter(status=Alert.Status.ACTIVE).count()
        acknowledged_alerts = Alert.objects.filter(status=Alert.Status.ACKNOWLEDGED).count()
        
        return Response({
            'sensors': {
                'total': total_sensors,
                'active': active_sensors,
                'maintenance': Sensor.objects.filter(status=Sensor.Status.MAINTENANCE).count(),
            },
            'readings': {
                'total': total_readings,
            },
            'alerts': {
                'active_unresolved': active_alerts,
                'acknowledged': acknowledged_alerts,
                'resolved': Alert.objects.filter(status=Alert.Status.RESOLVED).count(),
            }
        })
