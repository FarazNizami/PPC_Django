import time
import random
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction
from sensors.models import Sensor, SensorThreshold
from telemetry.models import Telemetry
from alerts.models import Alarm

class Command(BaseCommand):
    help = 'Runs the live SmartPlant Monitor simulator. Generates and validates telemetry for all 240 sensors every 5 seconds.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Starting Live SmartPlant Monitor Telemetry Simulator..."))
        self.stdout.write("Press Ctrl+C to stop.")

        sensors = Sensor.objects.filter(status=Sensor.Status.ACTIVE)
        if sensors.count() == 0:
            self.stdout.write(self.style.ERROR("No active sensors found! Please run 'python manage.py seed_demo_data' first."))
            return

        # Anomaly simulation state
        anomaly_active = False
        anomaly_timer = 0

        # Mapping bounds for prefixes
        bounds_map = {
            'BF_TEMP': (950, 1150),
            'BF_PRESS': (1.2, 1.6),
            'BF_TOP_PR': (0.2, 0.5),
            'BF_FLOW': (170000, 190000),
            'BF_LVL': (80, 92),
            'BF_COAL': (100, 220),
            'BF_VIB': (0.5, 3.5),
            'BF_SPD': (600, 1200),
            'BF_GAS': (1.5, 3.0),
            'SMS_TEMP': (1450, 1700),
            'SMS_FLOW': (5000, 9000),
            'SMS_PWR': (20, 60),
            'SMS_VIB': (1.0, 4.5),
            'SMS_LVL': (70, 95),
            'CST_SPD': (0.7, 2.0),
            'CST_TEMP': (800, 1100),
            'CST_WTR': (150, 300),
            'CST_VIB': (0.2, 2.5),
            'MIL_SPD': (50, 150),
            'MIL_TEMP': (900, 1200),
            'MIL_PWR': (15, 45),
            'MIL_PROD': (80, 150),
            'PBS_PRESS': (5.0, 10.0),
            'PBS_FLOW': (2000, 5000),
            'PBS_VIB': (0.8, 3.8),
            'SNT_TEMP': (1050, 1250),
            'SNT_SPD': (1.5, 4.0),
            'SNT_HUM': (6.0, 10.0),
            'CO_TEMP': (1000, 1200),
            'CO_PRESS': (2.0, 8.0),
            'CO_VIB': (1.5, 5.0),
            'BPP_STEAM': (20, 100),
            'BPP_RECOV': (70, 95),
            'BPP_WTR': (40, 120),
        }

        while True:
            try:
                # Randomly trigger a live pressure spike anomaly (2% chance per loop)
                if not anomaly_active and random.random() < 0.02:
                    anomaly_active = True
                    anomaly_timer = random.randint(6, 12)  # last for 30-60 seconds (6-12 ticks)
                    self.stdout.write(self.style.WARNING("\n!!! SIMULATION: Triggering high-load pressure/vibration spike anomaly !!!\n"))

                is_anomaly = anomaly_active
                now = timezone.now()
                telemetries_to_create = []

                # Group active alarms evaluation
                with transaction.atomic():
                    for sensor in sensors:
                        s_id = sensor.sensor_id
                        
                        # Find bounds matching prefix
                        matched = False
                        for prefix, bounds in bounds_map.items():
                            if s_id.startswith(prefix):
                                min_b, max_b = bounds
                                matched = True
                                break
                        
                        if not matched:
                            min_b, max_b = (10.0, 100.0)

                        # Generate natural fluctuation
                        val = random.uniform(min_b, max_b)

                        # Inject anomaly spikes
                        if is_anomaly:
                            if 'PRESS' in s_id or 'VIB' in s_id or 'TEMP' in s_id:
                                val = max_b + random.uniform(val * 0.15, val * 0.35)

                        # Add telemetry log
                        telemetries_to_create.append(Telemetry(
                            sensor=sensor,
                            value=val,
                            timestamp=now
                        ))

                        # Evaluate thresholds
                        thresholds = sensor.thresholds.filter(is_active=True)
                        for thresh in thresholds:
                            triggered = False
                            if thresh.min_value is not None and val < thresh.min_value:
                                triggered = True
                            if thresh.max_value is not None and val > thresh.max_value:
                                triggered = True

                            if triggered:
                                # Trigger Alarm if no active alarm exists for this threshold
                                active_alarm = Alarm.objects.filter(
                                    sensor=sensor,
                                    threshold=thresh,
                                    status__in=[Alarm.Status.ACTIVE, Alarm.Status.ACKNOWLEDGED]
                                ).first()
                                if not active_alarm:
                                    Alarm.objects.create(
                                        sensor=sensor,
                                        value=val,
                                        threshold=thresh,
                                        status=Alarm.Status.ACTIVE,
                                        triggered_at=now
                                    )
                                    self.stdout.write(self.style.ERROR(
                                        f"!!! ALARM TRIGGERED: {sensor.name} ({s_id}) = {val:.2f} (Limits: {thresh.min_value} - {thresh.max_value})"
                                    ))
                            else:
                                # Auto-resolve alert
                                active_alarm = Alarm.objects.filter(
                                    sensor=sensor,
                                    threshold=thresh,
                                    status__in=[Alarm.Status.ACTIVE, Alarm.Status.ACKNOWLEDGED]
                                ).first()
                                if active_alarm:
                                    active_alarm.status = Alarm.Status.RESOLVED
                                    active_alarm.resolved_at = now
                                    active_alarm.save()
                                    self.stdout.write(self.style.SUCCESS(
                                        f"--- ALARM RESOLVED: {sensor.name} ({s_id}) returned to normal level."
                                    ))

                    # Bulk create telemetry
                    Telemetry.objects.bulk_create(telemetries_to_create)

                # Output tick status
                self.stdout.write(f"[{now.strftime('%H:%M:%S')}] Simulated telemetry tick for {len(telemetries_to_create)} sensors.")

                # Handle anomaly countdown
                if anomaly_active:
                    anomaly_timer -= 1
                    if anomaly_timer <= 0:
                        anomaly_active = False
                        self.stdout.write(self.style.SUCCESS("\n--- SIMULATION: Plant anomaly resolved ---\n"))

                # Wait 5 seconds
                time.sleep(5)
                
            except KeyboardInterrupt:
                self.stdout.write(self.style.WARNING("\nSimulator stopped by user."))
                break
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Simulator Error: {e}"))
                time.sleep(5)
