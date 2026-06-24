from django.db import models
from django.utils import timezone
from django.conf import settings

class Plant(models.Model):
    name = models.CharField(max_length=200)
    location = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.name

class PlantDivision(models.Model):
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, related_name='divisions')
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, unique=True, help_text="Short code, e.g. BF, SMS, CST")
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.name} ({self.code})"

class SensorCategory(models.Model):
    name = models.CharField(max_length=100)
    unit = models.CharField(max_length=50)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.name} ({self.unit})"

class Sensor(models.Model):
    class Type(models.TextChoices):
        TEMPERATURE = 'temperature', 'Temperature'
        PRESSURE = 'pressure', 'Pressure'
        FLOW_RATE = 'flow_rate', 'Flow Rate'
        TANK_LEVEL = 'tank_level', 'Tank Level'
        POWER_CONSUMPTION = 'power_consumption', 'Power Consumption'
        VIBRATION = 'vibration', 'Vibration'
        MOTOR_SPEED = 'motor_speed', 'Motor Speed'
        GAS_PRESSURE = 'gas_pressure', 'Gas Pressure'
        HUMIDITY = 'humidity', 'Humidity'
        PRODUCTION_RATE = 'production_rate', 'Production Rate'
        WATER_FLOW = 'water_flow', 'Water Flow'
        ENERGY_USAGE = 'energy_usage', 'Energy Usage'
        OTHER = 'other', 'Other'

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        MAINTENANCE = 'maintenance', 'Maintenance'
        INACTIVE = 'inactive', 'Inactive'

    sensor_id = models.CharField(max_length=100, primary_key=True, help_text="Unique tag identifier, e.g., BF_PRESS_01")
    name = models.CharField(max_length=200)
    division = models.ForeignKey(PlantDivision, on_delete=models.CASCADE, related_name='sensors', null=True, blank=True)
    category = models.ForeignKey(SensorCategory, on_delete=models.SET_NULL, related_name='sensors', null=True, blank=True)
    
    # Kept for backward compatibility
    type = models.CharField(max_length=50, choices=Type.choices, default=Type.OTHER)
    unit = models.CharField(max_length=50, blank=True)
    location = models.CharField(max_length=200, default="Blast Furnace")
    
    status = models.CharField(max_length=50, choices=Status.choices, default=Status.ACTIVE)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.name} ({self.sensor_id})"

class SensorThreshold(models.Model):
    class Severity(models.TextChoices):
        INFO = 'info', 'Info'
        WARNING = 'warning', 'Warning'
        CRITICAL = 'critical', 'Critical'

    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='thresholds')
    min_value = models.FloatField(null=True, blank=True)
    max_value = models.FloatField(null=True, blank=True)
    severity = models.CharField(max_length=20, choices=Severity.choices, default=Severity.WARNING)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Threshold for {self.sensor.sensor_id}: Min={self.min_value}, Max={self.max_value} ({self.severity})"

class MaintenanceLog(models.Model):
    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='maintenance_logs')
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='performed_maintenance')
    description = models.TextField()
    performed_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Maintenance on {self.sensor.sensor_id} at {self.performed_at}"
