import random
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction
from django.contrib.auth import get_user_model
from accounts.models import UserProfile
from sensors.models import Plant, PlantDivision, SensorCategory, Sensor, SensorThreshold
from telemetry.models import Telemetry, SystemHealth
from alerts.models import Alarm

User = get_user_model()

class Command(BaseCommand):
    help = 'Seeds the database with users, plants, 240 sensors, and 500,000+ telemetry records.'

    def handle(self, *args, **options):
        self.stdout.write("Starting SmartPlant Monitor Demo Seeding...")

        # 1. Create Users & Profiles
        self.stdout.write("Seeding user accounts...")
        users_config = [
            {'username': 'admin', 'email': 'admin@smartplant.com', 'role': User.Role.ADMIN, 'pw': 'admin123'},
            {'username': 'engineer', 'email': 'engineer@smartplant.com', 'role': User.Role.ENGINEER, 'pw': 'engineer123'},
            {'username': 'operator', 'email': 'operator@smartplant.com', 'role': User.Role.OPERATOR, 'pw': 'operator123'},
            {'username': 'viewer', 'email': 'viewer@smartplant.com', 'role': User.Role.VIEWER, 'pw': 'viewer123'},
        ]
        
        users = {}
        for uc in users_config:
            user, created = User.objects.get_or_create(
                username=uc['username'],
                defaults={'email': uc['email']}
            )
            user.role = uc['role']
            user.is_staff = (uc['role'] == User.Role.ADMIN)
            user.is_superuser = (uc['role'] == User.Role.ADMIN)
            user.set_password(uc['pw'])
            user.save()
            users[uc['role']] = user
            
            # Profile
            UserProfile.objects.get_or_create(
                user=user,
                defaults={
                    'phone': '+91-9988776655',
                    'department': 'C&IT Department' if uc['role'] == User.Role.ADMIN else 'Operations',
                    'avatar_url': f'/static/images/avatars/{uc["username"]}.png'
                }
            )
        self.stdout.write("Users seeded successfully.")

        # 2. Create Plants and Divisions
        self.stdout.write("Seeding plants and divisions...")
        plant, _ = Plant.objects.get_or_create(
            name="SmartPlant Hub - NMDC Steel",
            defaults={'location': 'Nagarnar, Chhattisgarh', 'description': 'State-of-the-art Integrated Steel Plant.'}
        )

        divisions_data = [
            {'code': 'BF', 'name': 'Blast Furnace', 'desc': 'Primary ironmaking facility.'},
            {'code': 'SMS', 'name': 'Steel Melting Shop', 'desc': 'Oxygen converter steelmaking facility.'},
            {'code': 'CST', 'name': 'Caster', 'desc': 'Continuous slab casting facility.'},
            {'code': 'MIL', 'name': 'Mills', 'desc': 'Hot strip rolling mills facility.'},
            {'code': 'PBS', 'name': 'Power Blowing Station', 'desc': 'Turbo blowers supplying blast air.'},
            {'code': 'SNT', 'name': 'Sinter Plant', 'desc': 'Iron ore sintering facility.'},
            {'code': 'CO', 'name': 'Coke Oven', 'desc': 'Coal carbonization and coke production battery.'},
            {'code': 'BPP', 'name': 'By Product Plant', 'desc': 'Coke oven gas treatment and recovery plant.'},
        ]
        
        divisions = {}
        for dd in divisions_data:
            div, _ = PlantDivision.objects.get_or_create(
                code=dd['code'],
                defaults={'plant': plant, 'name': dd['name'], 'description': dd['desc']}
            )
            divisions[dd['code']] = div

        # 3. Create Sensor Categories
        self.stdout.write("Seeding sensor categories...")
        categories_data = {
            'Temperature': '°C',
            'Pressure': 'Kg/cm²',
            'Flow Rate': 'Nm³/hr',
            'Tank Level': '%',
            'Motor Speed': 'rpm',
            'Power Consumption': 'MW',
            'Gas Pressure': 'bar',
            'Humidity': '%RH',
            'Vibration': 'mm/s',
            'Production Rate': 'tph',
            'Water Flow': 'm³/h',
            'Energy Usage': 'MWh'
        }
        categories = {}
        for cat_name, unit in categories_data.items():
            cat, _ = SensorCategory.objects.get_or_create(
                name=cat_name,
                defaults={'unit': unit, 'description': f'Monitors physical {cat_name.lower()} parameters.'}
            )
            categories[cat_name] = cat

        # 4. Generate ~240 Sensors distributed across divisions
        self.stdout.write("Generating sensors config...")
        sensor_configs = {
            'BF': [
                ('BF_TEMP_{:02d}', 'Hearth Temp Channel {}', 'Temperature', 950, 1150),
                ('BF_PRESS_{:02d}', 'Blast Pressure Inlet {}', 'Pressure', 1.2, 1.6),
                ('BF_TOP_PR_{:02d}', 'Top Gas Pressure {}', 'Pressure', 0.2, 0.5),
                ('BF_FLOW_{:02d}', 'Blast Air Flow Channel {}', 'Flow Rate', 170000, 190000),
                ('BF_LVL_{:02d}', 'Cooling Tank Level {}', 'Tank Level', 80, 92),
                ('BF_COAL_{:02d}', 'Coal Injection Lance {}', 'Energy Usage', 100, 220),
                ('BF_VIB_{:02d}', 'Shell Vibration Sensor {}', 'Vibration', 0.5, 3.5),
                ('BF_SPD_{:02d}', 'Skip Car Motor Speed {}', 'Motor Speed', 600, 1200),
                ('BF_GAS_{:02d}', 'Coke Oven Gas Inlet {}', 'Gas Pressure', 1.5, 3.0),
            ],
            'SMS': [
                ('SMS_TEMP_{:02d}', 'Converter Temperature {}', 'Temperature', 1450, 1700),
                ('SMS_FLOW_{:02d}', 'Ladle Oxygen Flow {}', 'Flow Rate', 5000, 9000),
                ('SMS_PWR_{:02d}', 'Tilting Blower Power {}', 'Power Consumption', 20, 60),
                ('SMS_VIB_{:02d}', 'Converter Fan Vibration {}', 'Vibration', 1.0, 4.5),
                ('SMS_LVL_{:02d}', 'Water Cooling Level {}', 'Tank Level', 70, 95),
            ],
            'CST': [
                ('CST_SPD_{:02d}', 'Strand Casting Speed {}', 'Casting Speed', 0.7, 2.0),
                ('CST_TEMP_{:02d}', 'Slab Re-entry Temp {}', 'Temperature', 800, 1100),
                ('CST_WTR_{:02d}', 'Mold Cooling Water Flow {}', 'Water Flow', 150, 300),
                ('CST_VIB_{:02d}', 'Oscillator Vibration {}', 'Vibration', 0.2, 2.5),
            ],
            'MIL': [
                ('MIL_SPD_{:02d}', 'Roll Stand Speed {}', 'Motor Speed', 50, 150),
                ('MIL_TEMP_{:02d}', 'Reheating Furnace zone {}', 'Temperature', 900, 1200),
                ('MIL_PWR_{:02d}', 'Main Drive Motor Power {}', 'Power Consumption', 15, 45),
                ('MIL_PROD_{:02d}', 'Hot Strip Output TPH {}', 'Production Rate', 80, 150),
            ],
            'PBS': [
                ('PBS_PRESS_{:02d}', 'Turbo Compressor Press {}', 'Pressure', 5.0, 10.0),
                ('PBS_FLOW_{:02d}', 'Discharge Air Flow {}', 'Flow Rate', 2000, 5000),
                ('PBS_VIB_{:02d}', 'Blower Turbine Vibration {}', 'Vibration', 0.8, 3.8),
            ],
            'SNT': [
                ('SNT_TEMP_{:02d}', 'Ignition Hood Temp {}', 'Temperature', 1050, 1250),
                ('SNT_SPD_{:02d}', 'Sinter Strand Speed {}', 'Motor Speed', 1.5, 4.0),
                ('SNT_HUM_{:02d}', 'Raw Mix Moisture {}', 'Humidity', 6.0, 10.0),
            ],
            'CO': [
                ('CO_TEMP_{:02d}', 'Oven Flue Battery Temp {}', 'Temperature', 1000, 1200),
                ('CO_PRESS_{:02d}', 'Collector Main Gas Press {}', 'Gas Pressure', 2.0, 8.0),
                ('CO_VIB_{:02d}', 'Pusher Machine Vibration {}', 'Vibration', 1.5, 5.0),
            ],
            'BPP': [
                ('BPP_STEAM_{:02d}', 'Steam Generator output {}', 'Production Rate', 20, 100),
                ('BPP_RECOV_{:02d}', 'Coke Gas Recovery % {}', 'Tank Level', 70, 95),
                ('BPP_WTR_{:02d}', 'Tar Decanter Water flow {}', 'Water Flow', 40, 120),
            ],
        }

        # Exact target counts
        target_counts = {
            'BF': 54,
            'SMS': 35,
            'CST': 28,
            'MIL': 30,
            'PBS': 20,
            'SNT': 24,
            'CO': 25,
            'BPP': 22
        }

        sensors_list = []
        thresholds_list = []
        sensor_bounds = {}

        for code, count in target_counts.items():
            div = divisions[code]
            configs = sensor_configs[code]
            num_configs = len(configs)
            
            pattern_counts = {}
            for i in range(1, count + 1):
                config = configs[(i - 1) % num_configs]
                pattern = config[0]
                pattern_counts[pattern] = pattern_counts.get(pattern, 0) + 1
                seq = pattern_counts[pattern]
                
                s_id = pattern.format(seq)
                s_name = config[1].format(seq)
                cat_name = config[2]
                min_b, max_b = config[3], config[4]
                
                # Check category alias for units compatibility
                cat = categories.get(cat_name)
                if not cat:
                    # Fallback for dynamic units like Casting Speed, MW, etc.
                    unit_map = {
                        'Casting Speed': 'm/min',
                        'Power Consumption': 'MW',
                        'Production Rate': 'tph',
                        'Water Flow': 'm³/h',
                        'Energy Usage': 'Kg/THM' if 'COAL' in s_id else 'MWh',
                        'Vibration': 'mm/s',
                        'Motor Speed': 'rpm' if 'SPD' in s_id else 'm/min',
                    }
                    fallback_unit = unit_map.get(cat_name, 'N/A')
                    cat, _ = SensorCategory.objects.get_or_create(
                        name=cat_name,
                        defaults={'unit': fallback_unit, 'description': f'Category for {cat_name}'}
                    )
                    categories[cat_name] = cat
                
                sensor = Sensor(
                    sensor_id=s_id,
                    name=s_name,
                    division=div,
                    category=cat,
                    type=Sensor.Type.TEMPERATURE if cat.name == 'Temperature' else Sensor.Type.PRESSURE if cat.name == 'Pressure' else Sensor.Type.OTHER,
                    unit=cat.unit,
                    location=div.name,
                    status=Sensor.Status.ACTIVE,
                    description=f"{s_name} in {div.name}"
                )
                sensors_list.append(sensor)
                sensor_bounds[s_id] = (min_b, max_b)

        # Bulk create sensors
        self.stdout.write(f"Bulk creating {len(sensors_list)} sensors in database...")
        Sensor.objects.bulk_create(sensors_list, ignore_conflicts=True)
        
        # Refetch all sensors from DB to ensure primary keys are loaded
        db_sensors = {s.sensor_id: s for s in Sensor.objects.all()}

        # Create Thresholds for all sensors
        for s_id, bounds in sensor_bounds.items():
            sensor = db_sensors.get(s_id)
            if not sensor:
                continue
            min_b, max_b = bounds
            # Set alert thresholds slightly wider than normal bounds
            margin = (max_b - min_b) * 0.15
            thresholds_list.append(SensorThreshold(
                sensor=sensor,
                min_value=min_b - margin,
                max_value=max_b + margin,
                severity=SensorThreshold.Severity.WARNING if random.random() < 0.7 else SensorThreshold.Severity.CRITICAL,
                is_active=True
            ))

        self.stdout.write(f"Bulk creating {len(thresholds_list)} sensor thresholds...")
        SensorThreshold.objects.bulk_create(thresholds_list)

        # Cache thresholds in-memory to prevent N+1 queries inside the loop
        # We refetch them from the DB to ensure auto-increment primary keys are loaded
        db_thresholds = SensorThreshold.objects.all()
        sensor_thresholds_map = {t.sensor_id: t for t in db_thresholds}

        # 5. Generate 30 Days of Historical Telemetry Data
        # 30 days at 20-minute intervals: 30 * 24 * 3 = 2,160 readings per sensor.
        # Renders: 238 sensors * 2,160 = ~514,080 rows
        self.stdout.write("Generating 30 days of historical telemetry...")
        end_time = timezone.now()
        start_time = end_time - timedelta(days=30)
        
        time_step = timedelta(minutes=20)
        
        # Prepare list for bulk create chunks
        telemetries_to_create = []
        alarms_to_create = []
        
        total_steps = int(timedelta(days=30) / time_step)
        
        # We will iterate through steps and generate records.
        # To avoid memory overhead, we will do it day by day and bulk insert daily.
        for day in range(30):
            self.stdout.write(f"Simulating Day {day+1}/30...")
            day_start = start_time + timedelta(days=day)
            
            # Anomaly windows: random 2-hour window on Day 15 for pressure and vibration spikes
            is_anomaly_day = (day == 14)
            anomaly_start = day_start + timedelta(hours=10)
            anomaly_end = anomaly_start + timedelta(hours=2)
            
            # 72 steps of 20 minutes in a day
            for step in range(72):
                current_time = day_start + (step * time_step)
                is_anomaly_window = is_anomaly_day and (anomaly_start <= current_time <= anomaly_end)
                
                for s_id, bounds in sensor_bounds.items():
                    sensor = db_sensors.get(s_id)
                    min_b, max_b = bounds
                    
                    # Generate natural fluctuation
                    val = random.uniform(min_b, max_b)
                    
                    # Apply occasional spikes or anomalies (1% chance per step, or guaranteed in anomaly window)
                    if is_anomaly_window and ('PRESS' in s_id or 'VIB' in s_id):
                        val = max_b + random.uniform(val * 0.2, val * 0.4) # Severe spike
                    elif random.random() < 0.005:
                        val = max_b + random.uniform(val * 0.1, val * 0.2) # minor spike
                    elif random.random() < 0.005:
                        val = min_b - random.uniform(val * 0.1, val * 0.2) # drop
                    
                    telemetries_to_create.append(Telemetry(
                        sensor=sensor,
                        value=val,
                        timestamp=current_time
                    ))
                    
                    # Evaluate threshold and log Alarm if violated
                    # Get threshold in-memory to prevent N+1 queries
                    thresh = sensor_thresholds_map.get(s_id)
                    if thresh and thresh.is_active:
                        is_alarm = False
                        if thresh.min_value is not None and val < thresh.min_value:
                            is_alarm = True
                        if thresh.max_value is not None and val > thresh.max_value:
                            is_alarm = True
                            
                        if is_alarm:
                            alarms_to_create.append(Alarm(
                                sensor=sensor,
                                value=val,
                                threshold=thresh,
                                status=Alarm.Status.RESOLVED if not is_anomaly_window else Alarm.Status.ACTIVE,
                                triggered_at=current_time,
                                resolved_at=current_time + timedelta(minutes=40) if not is_anomaly_window else None
                            ))

            # Daily bulk save to avoid memory overflows (approx 17,136 records per day)
            with transaction.atomic():
                Telemetry.objects.bulk_create(telemetries_to_create)
                Alarm.objects.bulk_create(alarms_to_create)
            telemetries_to_create.clear()
            alarms_to_create.clear()

        # Seed System Health
        SystemHealth.objects.create(
            db_status="Online",
            telemetry_service="Online",
            alert_engine="Online",
            api_status="Online",
            bg_tasks="Running",
            timestamp=timezone.now()
        )

        self.stdout.write(self.style.SUCCESS("SmartPlant Monitor successfully seeded with 514,080 telemetry logs, users, sensors, and alarms!"))
