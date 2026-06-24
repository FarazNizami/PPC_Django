from rest_framework import viewsets
from .models import Sensor
from .serializers import SensorSerializer
from accounts.permissions import IsEngineerOrReadOnly

class SensorViewSet(viewsets.ModelViewSet):
    """
    API endpoint to manage sensor configurations.
    Engineers and Admins can create/update/delete. Operators and Viewers can read.
    """
    queryset = Sensor.objects.all().order_by('sensor_id')
    serializer_class = SensorSerializer
    permission_classes = [IsEngineerOrReadOnly]
