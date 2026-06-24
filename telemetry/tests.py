from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from sensors.models import Sensor, SensorThreshold
from telemetry.models import TelemetryReading, Telemetry
from alerts.models import AlertRule, Alert, Alarm
from dashboard.assistant import analyze_plant_data
from unittest import mock

class SensorSimulationTestCase(TestCase):
    def setUp(self):
        # Create test sensors
        self.temp_sensor = Sensor.objects.create(
            sensor_id='BF_TEMP_01',
            name='Hearth Cooling Water Temp',
            type=Sensor.Type.TEMPERATURE,
            unit='°C',
            location='Blast Furnace Hearth'
        )
        self.press_sensor = Sensor.objects.create(
            sensor_id='BF_PRESS_01',
            name='Cold Blast Pressure',
            type=Sensor.Type.PRESSURE,
            unit='bar',
            location='Power Blowing Station'
        )
        self.vib_sensor = Sensor.objects.create(
            sensor_id='BF_VIB_01',
            name='Turbo Blower Vibration',
            type=Sensor.Type.VIBRATION,
            unit='mm/s',
            location='Power House'
        )

        # Create alert rules
        self.press_rule = AlertRule.objects.create(
            sensor=self.press_sensor,
            name='High Pressure Alert',
            operator=AlertRule.Operator.GREATER_THAN,
            threshold=5.5,
            severity=AlertRule.Severity.CRITICAL,
            is_active=True
        )

    def test_sensors_creation(self):
        """Verify that test sensors are correctly configured in the database."""
        self.assertEqual(Sensor.objects.count(), 3)
        self.assertEqual(self.press_sensor.unit, 'bar')

    def test_alert_rule_evaluation(self):
        """Verify alert rules and alerts can be linked and status tracked."""
        now = timezone.now()
        # Create normal reading
        reading = TelemetryReading.objects.create(
            sensor=self.press_sensor,
            value=4.2,
            timestamp=now
        )
        self.assertEqual(TelemetryReading.objects.count(), 1)
        
        # Trigger an alert manually
        alert = Alert.objects.create(
            rule=self.press_rule,
            value=5.8,
            status=Alert.Status.ACTIVE,
            triggered_at=now
        )
        self.assertEqual(Alert.objects.filter(status=Alert.Status.ACTIVE).count(), 1)
        
        # Resolve the alert
        alert.status = Alert.Status.RESOLVED
        alert.resolved_at = now + timedelta(minutes=10)
        alert.save()
        self.assertEqual(Alert.objects.filter(status=Alert.Status.ACTIVE).count(), 0)
        self.assertEqual(Alert.objects.filter(status=Alert.Status.RESOLVED).count(), 1)


class AIAssistantTestCase(TestCase):
    def setUp(self):
        # Setup sensors
        self.press_sensor = Sensor.objects.create(
            sensor_id='BF_PRESS_01',
            name='Cold Blast Pressure',
            type=Sensor.Type.PRESSURE,
            unit='bar',
            location='Power Blowing Station'
        )
        self.vib_sensor = Sensor.objects.create(
            sensor_id='BF_VIB_01',
            name='Turbo Blower Vibration',
            type=Sensor.Type.VIBRATION,
            unit='mm/s',
            location='Power House'
        )

        # Setup threshold
        self.press_threshold = SensorThreshold.objects.create(
            sensor=self.press_sensor,
            min_value=1.2,
            max_value=5.5,
            severity=SensorThreshold.Severity.CRITICAL,
            is_active=True
        )

    def test_ai_assistant_pressure_spike_no_data(self):
        """Verify AI response when there is no historical spike."""
        response = analyze_plant_data("Why did pressure spike?")
        self.assertIn("no historical pressure alarms", response)

    def test_ai_assistant_pressure_spike_with_data(self):
        """Verify AI response correlates spikes with blower vibration."""
        now = timezone.now()
        # Create pressure spike alarm
        Alarm.objects.create(
            sensor=self.press_sensor,
            value=6.4,
            threshold=self.press_threshold,
            status=Alarm.Status.RESOLVED,
            triggered_at=now,
            resolved_at=now + timedelta(minutes=10)
        )
        # Create high vibration reading at same time
        Telemetry.objects.create(
            sensor=self.vib_sensor,
            value=4.8,
            timestamp=now
        )

        response = analyze_plant_data("Why did pressure spike?")
        self.assertIn("Sensor **Cold Blast Pressure (BF_PRESS_01)** spiked to **6.40 bar**", response)
        self.assertIn("Blower Vibration", response)
        self.assertIn("compressor surge", response)

    def test_ai_assistant_abnormal_sensors_active(self):
        """Verify AI spots sensors with active alerts."""
        now = timezone.now()
        Alarm.objects.create(
            sensor=self.press_sensor,
            value=6.1,
            threshold=self.press_threshold,
            status=Alarm.Status.ACTIVE,
            triggered_at=now
        )
        response = analyze_plant_data("Which sensor has abnormal readings?")
        self.assertIn("active alarms", response)
        self.assertIn("Cold Blast Pressure", response)

    def test_ai_assistant_summary(self):
        """Verify AI performance summary contains health score and metrics."""
        response = analyze_plant_data("Summarize plant performance.")
        self.assertIn("Plant Performance Operations Summary", response)
        self.assertIn("Overall Plant Health", response)

    @mock.patch('urllib.request.urlopen')
    def test_ai_assistant_llm_success(self, mock_urlopen):
        """Verify AI Assistant succeeds using mocked Gemini LLM response."""
        from django.conf import settings
        import io
        
        old_key = getattr(settings, 'GEMINI_API_KEY', None)
        settings.GEMINI_API_KEY = "test_key_abc_123"
        try:
            mock_response = io.BytesIO(b'''{
                "candidates": [{
                    "content": {
                        "parts": [{
                            "text": "The pressure spiked because of raw material blockage in tuyere 4."
                        }]
                    }
                }]
            }''')
            mock_urlopen.return_value.__enter__.return_value = mock_response
 
            response = analyze_plant_data("Why did pressure spike?")
            self.assertIn("AI Assistant (Gemini)", response)
            self.assertIn("raw material blockage", response)
        finally:
            settings.GEMINI_API_KEY = old_key

    @mock.patch('urllib.request.urlopen')
    def test_ai_assistant_llm_failure_fallback(self, mock_urlopen):
        """Verify AI Assistant falls back to rule-based engine when API call fails."""
        from django.conf import settings
        
        old_key = getattr(settings, 'GEMINI_API_KEY', None)
        settings.GEMINI_API_KEY = "test_key_abc_123"
        try:
            mock_urlopen.side_effect = Exception("API quota exceeded")
            
            response = analyze_plant_data("Why did pressure spike?")
            self.assertNotIn("AI Assistant (Gemini)", response)
            self.assertIn("no historical pressure alarms", response)
        finally:
            settings.GEMINI_API_KEY = old_key
