from rest_framework import serializers
from .models import AlertRule, Alert
from accounts.serializers import UserSerializer

class AlertRuleSerializer(serializers.ModelSerializer):
    sensor_name = serializers.ReadOnlyField(source='sensor.name')

    class Meta:
        model = AlertRule
        fields = '__all__'


class AlertSerializer(serializers.ModelSerializer):
    rule_name = serializers.ReadOnlyField(source='rule.name')
    sensor_id = serializers.ReadOnlyField(source='rule.sensor.sensor_id')
    acknowledged_by_details = UserSerializer(source='acknowledged_by', read_only=True)

    class Meta:
        model = Alert
        fields = (
            'id', 'rule', 'rule_name', 'sensor_id', 'value', 'status',
            'triggered_at', 'acknowledged_at', 'acknowledged_by',
            'acknowledged_by_details', 'resolved_at'
        )
        read_only_fields = ('triggered_at', 'acknowledged_at', 'acknowledged_by', 'resolved_at')
