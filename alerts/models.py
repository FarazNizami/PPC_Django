from django.db import models
from django.utils import timezone
from django.conf import settings
from sensors.models import Sensor

class AlertRule(models.Model):
    class Operator(models.TextChoices):
        GREATER_THAN = 'gt', 'Greater Than (>)'
        LESS_THAN = 'lt', 'Less Than (<)'
        EQUAL = 'eq', 'Equal (=)'
        GREATER_EQUAL = 'gte', 'Greater Or Equal (>=)'
        LESS_EQUAL = 'lte', 'Less Or Equal (<=)'

    class Severity(models.TextChoices):
        INFO = 'info', 'Info'
        WARNING = 'warning', 'Warning'
        CRITICAL = 'critical', 'Critical'

    name = models.CharField(max_length=200)
    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='alert_rules')
    operator = models.CharField(max_length=10, choices=Operator.choices, default=Operator.GREATER_THAN)
    threshold = models.FloatField()
    severity = models.CharField(max_length=20, choices=Severity.choices, default=Severity.WARNING)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.name} ({self.sensor.sensor_id} {self.get_operator_display()} {self.threshold})"


class Alert(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        ACKNOWLEDGED = 'acknowledged', 'Acknowledged'
        RESOLVED = 'resolved', 'Resolved'

    rule = models.ForeignKey(AlertRule, on_delete=models.CASCADE, related_name='alerts')
    value = models.FloatField(help_text="The sensor value that triggered the alert")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    triggered_at = models.DateTimeField(default=timezone.now, db_index=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='acknowledged_alerts'
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-triggered_at']

    def __str__(self):
        return f"Alert for {self.rule.name} - Status: {self.status} (Value: {self.value})"


class Alarm(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        ACKNOWLEDGED = 'acknowledged', 'Acknowledged'
        RESOLVED = 'resolved', 'Resolved'

    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='alarms')
    value = models.FloatField()
    threshold = models.ForeignKey('sensors.SensorThreshold', on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    triggered_at = models.DateTimeField(default=timezone.now, db_index=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='acknowledged_alarms'
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-triggered_at']

    def __str__(self):
        return f"Alarm for {self.sensor.sensor_id} - Status: {self.status} (Value: {self.value})"


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification to {self.user.username}: {self.message[:30]}"
