from rest_framework import viewsets, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from .models import TelemetryReading, BlastPressure, BlastFlow, Temperature, CppPciWeights, Press
from .serializers import (
    TelemetryReadingSerializer, BlastPressureSerializer, BlastFlowSerializer,
    TemperatureSerializer, CppPciWeightsSerializer, PressSerializer
)
from accounts.permissions import IsOperatorOrReadOnly

class TelemetryReadingViewSet(viewsets.ModelViewSet):
    """
    API endpoint for generic time-series telemetry data.
    """
    queryset = TelemetryReading.objects.all()
    serializer_class = TelemetryReadingSerializer
    permission_classes = [IsOperatorOrReadOnly]

    def get_queryset(self):
        sensor_id = self.request.query_params.get('sensor_id', None)
        if sensor_id is not None:
            return self.queryset.filter(sensor__sensor_id=sensor_id)
        return self.queryset


class BlastPressureViewSet(viewsets.ModelViewSet):
    queryset = BlastPressure.objects.all()
    serializer_class = BlastPressureSerializer
    permission_classes = [IsOperatorOrReadOnly]


class BlastFlowViewSet(viewsets.ModelViewSet):
    queryset = BlastFlow.objects.all()
    serializer_class = BlastFlowSerializer
    permission_classes = [IsOperatorOrReadOnly]


class TemperatureViewSet(viewsets.ModelViewSet):
    queryset = Temperature.objects.all()
    serializer_class = TemperatureSerializer
    permission_classes = [IsOperatorOrReadOnly]


class CppPciWeightsViewSet(viewsets.ModelViewSet):
    queryset = CppPciWeights.objects.all()
    serializer_class = CppPciWeightsSerializer
    permission_classes = [IsOperatorOrReadOnly]


class PressViewSet(viewsets.ModelViewSet):
    queryset = Press.objects.all()
    serializer_class = PressSerializer
    permission_classes = [IsOperatorOrReadOnly]


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def get_latest_industrial_data(request):
    """
    Retrieve the latest records for all plant monitoring parameters,
    combining legacy models with generic telemetry data from the simulator.
    """
    from sensors.models import PlantDivision, Sensor
    from .models import Telemetry

    # 1. Fetch latest readings for all divisions
    data = {}
    divisions = PlantDivision.objects.all()
    for div in divisions:
        div_data = {}
        sensors = Sensor.objects.filter(division=div)
        for sensor in sensors:
            latest_r = Telemetry.objects.filter(sensor=sensor).order_by('-timestamp').first()
            if latest_r:
                div_data[sensor.sensor_id] = latest_r.value
        data[div.code.lower()] = div_data

    # 2. Maintain legacy keys for backward compatibility in dashboard live chart and legacy BF page
    legacy_data = {
        'latest_blast_pressure': {
            'cold_blast_pressure': data.get('bf', {}).get('BF_PRESS_01', 4.2),
            'hot_blast_temperature': data.get('bf', {}).get('BF_TEMP_01', 55.0),
            'coal_injection_rate': data.get('bf', {}).get('BF_PWR_01', 45.0)
        },
        'latest_blast_flow': {
            'hot_metal_temp_th1': data.get('bf', {}).get('BF_TEMP_01', 55.0),
            'hot_metal_temp_th2': data.get('bf', {}).get('BF_TEMP_02', 55.0)
        },
        'latest_temperature': {
            'tuyere_cooling_total_flow': data.get('bf', {}).get('BF_TEMP_01', 55.0)
        },
        'latest_cpp_pci_weights': {
            'feed_tank_1': data.get('bf', {}).get('BF_PWR_01', 45.0)
        },
        'latest_press': {
            'ff_spray_press': data.get('bf', {}).get('BF_VIB_01', 1.2)
        }
    }
    data.update(legacy_data)

    return Response(data)
