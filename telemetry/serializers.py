from rest_framework import serializers
from .models import TelemetryReading, BlastPressure, BlastFlow, Temperature, CppPciWeights, Press

class TelemetryReadingSerializer(serializers.ModelSerializer):
    sensor_name = serializers.ReadOnlyField(source='sensor.name')

    class Meta:
        model = TelemetryReading
        fields = ('id', 'sensor', 'sensor_name', 'value', 'timestamp')


class BlastPressureSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlastPressure
        fields = '__all__'


class BlastFlowSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlastFlow
        fields = '__all__'


class TemperatureSerializer(serializers.ModelSerializer):
    class Meta:
        model = Temperature
        fields = '__all__'


class CppPciWeightsSerializer(serializers.ModelSerializer):
    class Meta:
        model = CppPciWeights
        fields = '__all__'


class PressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Press
        fields = '__all__'
