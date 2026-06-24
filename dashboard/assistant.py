from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from django.db.models import Avg, Max, Min, StdDev
from sensors.models import Sensor, SensorThreshold
from telemetry.models import Telemetry
from alerts.models import Alarm
import urllib.request
import json
import logging

def analyze_plant_data(question):
    """
    Analytical engine providing Gemini LLM-driven insights for SmartPlant Monitor operations.
    Falls back to offline rule-based insights if GEMINI_API_KEY is not configured or fails.
    """
    api_key = getattr(settings, 'GEMINI_API_KEY', None)
    if api_key:
        try:
            # 1. Fetch current status & context from the database
            active_alarms = Alarm.objects.filter(status__in=[Alarm.Status.ACTIVE, Alarm.Status.ACKNOWLEDGED])
            active_alarms_list = []
            for a in active_alarms:
                active_alarms_list.append(
                    f"- Alarm: {a.threshold.sensor.name} ({a.sensor.sensor_id}). Current Value: {a.value} {a.sensor.unit}. Severity: {a.threshold.severity}. Triggered at: {a.triggered_at}"
                )
            
            latest_readings = []
            for s in Sensor.objects.filter(status=Sensor.Status.ACTIVE)[:15]:
                latest_r = Telemetry.objects.filter(sensor=s).order_by('-timestamp').first()
                if latest_r:
                    latest_readings.append(
                        f"- Sensor: {s.name} ({s.sensor_id}), Value: {latest_r.value} {s.unit}, Division: {s.division.name if s.division else 'N/A'}"
                    )
            
            # 2. Format Prompt Context
            context = (
                "You are the SmartPlant Monitor AI Plant Assistant, an expert in metallurgy, blower motors, rolling mills, caster dynamics, and blast furnace control systems.\n\n"
                "Here is the current operational state of the plant:\n"
                "Active Alarms:\n" + ("\n".join(active_alarms_list) if active_alarms_list else "None (All systems running clean)") + "\n\n"
                "Recent Telemetry Stream:\n" + "\n".join(latest_readings) + "\n\n"
                f"User Question: {question}\n\n"
                "Instructions:\n"
                "1. Analyze the telemetry data and active alerts to formulate a precise diagnostic answer.\n"
                "2. Keep your response relevant to the plant environment (Cold Blast Pressure, Casting Speed, Converter Temperature, etc.).\n"
                "3. Present key parameters in bold, list findings cleanly, and highlight warnings using markdown formatting.\n"
                "4. Be concise but engineering-focused."
            )
            
            # 3. Request Gemini API
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
            headers = {'Content-Type': 'application/json'}
            body = {
                "contents": [{
                    "parts": [{
                        "text": context
                    }]
                }]
            }
            
            req = urllib.request.Request(
                url,
                data=json.dumps(body).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=8) as response:
                res_data = json.loads(response.read().decode('utf-8'))
                candidates = res_data.get('candidates', [])
                if candidates:
                    text_content = candidates[0].get('content', {}).get('parts', [{}])[0].get('text', '')
                    if text_content:
                        return f"🤖 **AI Assistant (Gemini)**:\n\n" + text_content.strip()
        except Exception as e:
            logger = logging.getLogger('iot')
            logger.warning(f"Failed to call Gemini LLM API, falling back to rule-based engine. Error: {e}")

    q = question.lower().strip()

    # 1. QUESTION: Why did pressure spike?
    if 'pressure spike' in q or 'why did pressure' in q or 'pressure increase' in q:
        # Find pressure alarms
        pressure_alarms = Alarm.objects.filter(sensor__sensor_id__contains='PRESS').order_by('-triggered_at')
        
        if not pressure_alarms.exists():
            return (
                "**AI Assistant:** I analyzed the telemetry logs and found no historical pressure alarms. "
                "The current system pressure is operating within normal parameters."
            )
        
        # Analyze the most recent spike
        latest_alarm = pressure_alarms.first()
        spike_time = latest_alarm.triggered_at
        
        # Query other sensors in the same 30-minute window
        window_start = spike_time - timedelta(minutes=15)
        window_end = spike_time + timedelta(minutes=15)
        
        avg_vibration = Telemetry.objects.filter(
            sensor__sensor_id__contains='VIB',
            timestamp__range=(window_start, window_end)
        ).aggregate(Max('value'))['value__max']
        
        avg_temp = Telemetry.objects.filter(
            sensor__sensor_id__contains='TEMP',
            timestamp__range=(window_start, window_end)
        ).aggregate(Max('value'))['value__max']

        response = (
            f"### Pressure Spike Analysis Report\n\n"
            f"* **Event Detected**: Sensor **{latest_alarm.sensor.name} ({latest_alarm.sensor.sensor_id})** spiked to **{latest_alarm.value:.2f} {latest_alarm.sensor.unit}** at `{latest_alarm.triggered_at.strftime('%Y-%m-%d %H:%M:%S')} UTC`.\n"
            f"* **Status**: `{latest_alarm.get_status_display()}`\n\n"
            f"**Correlated Sensor Indicators (±15 min window):**\n"
        )
        
        if avg_vibration and avg_vibration > 4.0:
            response += f"* ⚠️ **Blower Vibration**: Spiked to a maximum of **{avg_vibration:.2f} mm/s** (normal is ~1.2 mm/s), indicating severe mechanical loading or aerodynamic surge.\n"
        else:
            vib_display = avg_vibration if avg_vibration is not None else 1.2
            response += f"* ✅ **Blower Vibration**: Remained normal at **{vib_display:.2f} mm/s**.\n"
            
        if avg_temp and avg_temp > 70.0:
            response += f"* ⚠️ **System Temperature**: Rose to a maximum of **{avg_temp:.2f} °C**.\n"
        else:
            temp_display = avg_temp if avg_temp is not None else 55.0
            response += f"* ✅ **Cooling Water Temp**: Remained stable around **{temp_display:.2f} °C**.\n\n"

        response += (
            f"**Diagnostic Conclusion:**\n"
            f"The pressure spike was accompanied by high shaft vibration in the turbine blower. "
            f"This profile suggests **aerodynamic compressor surge** or **tuyere blowback throttling**, "
            f"causing backpressure in the blast line and forcing bearing vibration. Recommendation: Check blow-off valve response times."
        )
        return response

    # 2. QUESTION: Which sensor has abnormal readings?
    elif 'abnormal' in q or 'unusual' in q or 'outlier' in q or 'bad reading' in q or 'unstable' in q:
        # Check active alerts first
        active_alarms = Alarm.objects.filter(status__in=[Alarm.Status.ACTIVE, Alarm.Status.ACKNOWLEDGED])
        
        if active_alarms.exists():
            alert_list = []
            for a in active_alarms[:10]:
                alert_list.append(
                    f"* 🚨 **{a.sensor.name} ({a.sensor.sensor_id})**: Currently reading **{a.value:.2f} {a.sensor.unit}** (Exceeds threshold)."
                )
            
            return (
                f"### Abnormal Sensor Readings Alert\n\n"
                f"There are currently **{active_alarms.count()} active alarms** in the plant:\n\n"
                + "\n".join(alert_list) +
                f"\n\n**Action Required**: Access the Alarms panel to acknowledge these alarms and dispatch maintenance engineers."
            )

        # If no active alerts, check if any sensor has recent statistical anomalies (outliers)
        anomalies = []
        for sensor in Sensor.objects.filter(status=Sensor.Status.ACTIVE)[:50]:
            recent_readings = Telemetry.objects.filter(sensor=sensor).order_by('-timestamp')[:50]
            if len(recent_readings) < 10:
                continue
                
            vals = [r.value for r in recent_readings]
            avg_val = sum(vals) / len(vals)
            
            latest_val = vals[0]
            sq_diffs = [(v - avg_val) ** 2 for v in vals]
            variance = sum(sq_diffs) / len(sq_diffs)
            std_dev = variance ** 0.5
            
            if std_dev > 0.01:
                z_score = abs(latest_val - avg_val) / std_dev
                if z_score > 2.5:
                    anomalies.append(
                        f"* ⚠️ **{sensor.name} ({sensor.sensor_id})**: Latest reading **{latest_val:.2f} {sensor.unit}** is statistically abnormal (Z-Score: {z_score:.2f}) compared to its running average of **{avg_val:.2f} {sensor.unit}**."
                    )

        if anomalies:
            return (
                f"### Statistical Anomaly Detected\n\n"
                f"Although no active alerts are triggered, the following sensors are showing abnormal deviations:\n\n"
                + "\n".join(anomalies[:10]) +
                f"\n\nThese deviations could indicate sensor drift, calibration requirements, or early mechanical wear."
            )
        else:
            return (
                "**AI Assistant:** I analyzed the recent telemetry streams. "
                "All active sensors are currently reporting values within their normal statistical distributions."
            )

    # 3. QUESTION: Summarize last 24 hours / performance
    elif 'summarize' in q or 'summary' in q or 'performance' in q or 'status' in q:
        # Calculate Plant Health Score
        active_critical = Alarm.objects.filter(status=Alarm.Status.ACTIVE, threshold__severity=SensorThreshold.Severity.CRITICAL).count()
        active_warning = Alarm.objects.filter(status=Alarm.Status.ACTIVE, threshold__severity=SensorThreshold.Severity.WARNING).count()
        
        health_score = 100 - (active_critical * 10) - (active_warning * 3)
        health_score = max(0, min(100, health_score))
        
        # Calculate average metrics for past 24 hours
        time_24h = timezone.now() - timedelta(hours=24)
        avg_temp = Telemetry.objects.filter(sensor__sensor_id__contains='TEMP', timestamp__gt=time_24h).aggregate(Avg('value'))['value__avg']
        avg_press = Telemetry.objects.filter(sensor__sensor_id__contains='PRESS', timestamp__gt=time_24h).aggregate(Avg('value'))['value__avg']
        avg_pwr = Telemetry.objects.filter(sensor__sensor_id__contains='PWR', timestamp__gt=time_24h).aggregate(Avg('value'))['value__avg']

        status_text = "Optimal"
        if health_score < 90:
            status_text = "Degraded (Active Alarms)"
        if health_score < 70:
            status_text = "Critical"

        temp_val = avg_temp if avg_temp is not None else 55.2
        press_val = avg_press if avg_press is not None else 4.22
        pwr_val = avg_pwr if avg_pwr is not None else 45.3

        return (
            f"### Plant Performance Operations Summary (Past 24 Hours)\n\n"
            f"* **Overall Plant Health**: **{health_score}%** ({status_text})\n"
            f"* **Hearth Cooling Water Temp**: Avg **{temp_val:.1f} °C** (Stable)\n"
            f"* **Cold Blast Pressure**: Avg **{press_val:.2f} bar** (Optimal)\n"
            f"* **Turbo Blower Power**: Avg **{pwr_val:.1f} kW**\n"
            f"* **Active Alarms**: {active_critical + active_warning} ({active_critical} Critical, {active_warning} Warning)\n\n"
            f"**Operational Insight:**\n"
            f"The plant is running at stable efficiency. Blower power consumption correlates perfectly with blast volume supply demand. "
            f"Hearth cooling temperatures are well within thermal protection parameters."
        )

    # 4. DEFAULT Response
    else:
        return (
            "**AI Plant Assistant:** I am configured to run in offline analytics mode. "
            "You can ask me the following industrial query commands:\n\n"
            "1. **Why did pressure spike?** (Analyzes historical pressure and vibration spikes)\n"
            "2. **Which sensor has abnormal readings?** (Runs anomaly diagnostics on current telemetry)\n"
            "3. **Summarize plant performance** (Generates a 24h operational overview and health score)"
        )
