import random
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction
from sensors.models import Sensor
from telemetry.models import TelemetryReading
from alerts.models import AlertRule, Alert

class Command(BaseCommand):
    help = 'Seeds the database with 30 days of realistic Industrial IoT telemetry data and demo configurations.'

    def handle(self, *args, **options):
        self.stdout.write("Starting demo plant configuration seeding...")
        
        # 1. Create Sensors
        sensors_data = [
            {
                'sensor_id': 'BF_TEMP_01',
                'name': 'Hearth Cooling Water Temp',
                'type': Sensor.Type.TEMPERATURE,
                'unit': '°C',
                'location': 'Blast Furnace Hearth',
                'description': 'Monitors the cooling water outlet temperature of the hearth jacket.'
            },
            {
                'sensor_id': 'BF_PRESS_01',
                'name': 'Cold Blast Pressure',
                'type': Sensor.Type.PRESSURE,
                'unit': 'bar',
                'location': 'Power Blowing Station',
                'description': 'Monitors the blast air inlet pressure supplied to the tuveres.'
            },
            {
                'sensor_id': 'BF_FLOW_01',
                'name': 'Oxygen Injection Flow Rate',
                'type': Sensor.Type.FLOW_RATE,
                'unit': 'm³/h',
                'location': 'Tuyere Platform',
                'description': 'Monitors the flow rate of enriched oxygen injection.'
            },
            {
                'sensor_id': 'BF_LVL_01',
                'name': 'Cooling Water Tank Level',
                'type': Sensor.Type.TANK_LEVEL,
                'unit': '%',
                'location': 'Water Utility Plant',
                'description': 'Main supply reservoir tank level for plant cooling systems.'
            },
            {
                'sensor_id': 'BF_PWR_01',
                'name': 'Main Blower Motor Power',
                'type': Sensor.Type.POWER_CONSUMPTION,
                'unit': 'kW',
                'location': 'Power House',
                'description': 'Active power consumption of the main blast air turbo blower.'
            },
            {
                'sensor_id': 'BF_VIB_01',
                'name': 'Turbo Blower Vibration',
                'type': Sensor.Type.VIBRATION,
                'unit': 'mm/s',
                'location': 'Power House',
                'description': 'Seismic vibration velocity monitored on the main blower drive bearing.'
            }
        ]

        sensors = {}
        for s_data in sensors_data:
            sensor, created = Sensor.objects.update_or_create(
                sensor_id=s_data['sensor_id'],
                defaults=s_data
            )
            sensors[sensor.sensor_id] = sensor
            if created:
                self.stdout.write(f"Created Sensor: {sensor.name}")
            else:
                self.stdout.write(f"Updated Sensor: {sensor.name}")

        # 2. Create Alert Rules
        self.stdout.write("Configuring threshold alert rules...")
        rules_data = [
            {
                'sensor': sensors['BF_PRESS_01'],
                'name': 'High Cold Blast Pressure Alert',
                'operator': AlertRule.Operator.GREATER_THAN,
                'threshold': 5.5,
                'severity': AlertRule.Severity.CRITICAL,
                'is_active': True
            },
            {
                'sensor': sensors['BF_VIB_01'],
                'name': 'High Turbo Blower Vibration Warning',
                'operator': AlertRule.Operator.GREATER_THAN,
                'threshold': 4.0,
                'severity': AlertRule.Severity.WARNING,
                'is_active': True
            },
            {
                'sensor': sensors['BF_TEMP_01'],
                'name': 'Hearth Overheating Alert',
                'operator': AlertRule.Operator.GREATER_THAN,
                'threshold': 80.0,
                'severity': AlertRule.Severity.CRITICAL,
                'is_active': True
            }
        ]
        
        rules = {}
        for r_data in rules_data:
            rule, created = AlertRule.objects.update_or_create(
                sensor=r_data['sensor'],
                name=r_data['name'],
                defaults=r_data
            )
            rules[rule.sensor.sensor_id] = rule

        # 3. Generate 30 Days of History
        self.stdout.write("Generating 30 days of historical telemetry...")
        end_time = timezone.now()
        start_time = end_time - timedelta(days=30)
        
        time_step = timedelta(minutes=10)
        current_time = start_time
        
        readings_to_create = []
        alerts_to_create = []
        
        # Determine specific anomaly time (e.g. 15 days ago)
        anomaly_start = start_time + timedelta(days=15, hours=10)
        anomaly_end = anomaly_start + timedelta(hours=2)

        # Baseline parameters
        temp_base = 55.0
        press_base = 4.2
        flow_base = 120.0
        lvl_base = 80.0
        pwr_base = 45.0
        vib_base = 1.2
        
        total_steps = int(timedelta(days=30) / time_step)
        step_count = 0
        
        while current_time < end_time:
            step_count += 1
            if step_count % 1000 == 0:
                self.stdout.write(f"Generating data step {step_count}/{total_steps}...")

            # Is this step in the anomaly window?
            is_anomaly = anomaly_start <= current_time <= anomaly_end
            
            # 1. Temperature Simulation
            # Diurnal cycle (warmer during day, cooler at night)
            hour_val = current_time.hour
            diurnal_var = 5.0 * (1.0 - abs(hour_val - 14) / 12.0)
            temp = temp_base + diurnal_var + random.uniform(-1.5, 1.5)
            if is_anomaly:
                temp += random.uniform(5.0, 10.0) # minor temp rise

            # 2. Pressure Simulation (has major spike in anomaly window)
            if is_anomaly:
                # Spike to 6.2 - 6.8 bar
                press = press_base + 2.0 + random.uniform(0.0, 0.6)
            else:
                press = press_base + random.uniform(-0.15, 0.15)

            # 3. Flow Rate Simulation (follows pressure)
            flow = flow_base + (press - press_base) * 15.0 + random.uniform(-3.0, 3.0)

            # 4. Tank Level Simulation (Sawtooth emptying/filling pattern)
            # Cycle peaks every 12 hours
            cycle_pos = (current_time.hour * 60 + current_time.minute) % 720
            if cycle_pos < 540: # 9 hours filling
                lvl = 40.0 + (50.0 * (cycle_pos / 540.0)) + random.uniform(-0.5, 0.5)
            else: # 3 hours emptying
                lvl = 90.0 - (50.0 * ((cycle_pos - 540) / 180.0)) + random.uniform(-0.5, 0.5)

            # 5. Power Consumption Simulation (follows flow rate/pressure)
            pwr = pwr_base + (press - press_base) * 8.0 + random.uniform(-1.0, 1.0)

            # 6. Vibration Simulation (major spike in anomaly window due to turbine pressure load)
            if is_anomaly:
                vib = vib_base + 3.2 + random.uniform(-0.3, 0.3) # Spikes to 4.4 - 5.0 mm/s
            else:
                vib = vib_base + random.uniform(-0.1, 0.1)

            # Package records
            readings = [
                TelemetryReading(sensor=sensors['BF_TEMP_01'], value=temp, timestamp=current_time),
                TelemetryReading(sensor=sensors['BF_PRESS_01'], value=press, timestamp=current_time),
                TelemetryReading(sensor=sensors['BF_FLOW_01'], value=flow, timestamp=current_time),
                TelemetryReading(sensor=sensors['BF_LVL_01'], value=lvl, timestamp=current_time),
                TelemetryReading(sensor=sensors['BF_PWR_01'], value=pwr, timestamp=current_time),
                TelemetryReading(sensor=sensors['BF_VIB_01'], value=vib, timestamp=current_time)
            ]
            readings_to_create.extend(readings)

            # Check and create historical alarms during anomaly
            if is_anomaly:
                # Trigger Pressure Alert
                if press > rules['BF_PRESS_01'].threshold:
                    alerts_to_create.append(Alert(
                        rule=rules['BF_PRESS_01'],
                        value=press,
                        status=Alert.Status.RESOLVED,
                        triggered_at=current_time,
                        resolved_at=anomaly_end + timedelta(minutes=10)
                    ))
                # Trigger Vibration Alert
                if vib > rules['BF_VIB_01'].threshold:
                    alerts_to_create.append(Alert(
                        rule=rules['BF_VIB_01'],
                        value=vib,
                        status=Alert.Status.RESOLVED,
                        triggered_at=current_time,
                        resolved_at=anomaly_end + timedelta(minutes=10)
                    ))

            current_time += time_step

        # Bulk Create readings and alerts in transaction
        self.stdout.write("Saving telemetry logs to database (bulk create)...")
        with transaction.atomic():
            # Create in chunks to avoid memory overflows
            chunk_size = 5000
            for i in range(0, len(readings_to_create), chunk_size):
                TelemetryReading.objects.bulk_create(readings_to_create[i:i+chunk_size])
            
            Alert.objects.bulk_create(alerts_to_create)
            
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(readings_to_create)} telemetry points and {len(alerts_to_create)} historical alerts!"))
