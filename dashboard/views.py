import csv
from django.http import HttpResponse, StreamingHttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.db.models import Avg, Max, Min, StdDev, Count, Q
from django.utils import timezone
from datetime import timedelta
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from sensors.models import Plant, PlantDivision, SensorCategory, Sensor, SensorThreshold, MaintenanceLog
from telemetry.models import Telemetry, SystemHealth
from alerts.models import Alarm, Notification
from .assistant import analyze_plant_data

# 1. Landing Page (Public)
def landing_page(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'pages/landing.html')

# 2. Login Page
def user_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if not username or not password:
            messages.error(request, 'Please provide both username and password.')
            return render(request, 'pages/login.html')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
            return render(request, 'pages/login.html')
    return render(request, 'pages/login.html')

# 3. Logout
def user_logout(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')

# 4. User Profile
@login_required(login_url='login')
def user_profile(request):
    profile = getattr(request.user, 'profile', None)
    return render(request, 'pages/profile.html', {
        'profile': profile,
        'user': request.user
    })

# 5. Main Dashboard (Authenticated)
@login_required(login_url='login')
def dashboard_live(request):
    sensors = Sensor.objects.all()
    active_alarms = Alarm.objects.filter(status=Alarm.Status.ACTIVE)
    
    # Calculate Plant Health Score
    critical_count = active_alarms.filter(threshold__severity=SensorThreshold.Severity.CRITICAL).count()
    warning_count = active_alarms.filter(threshold__severity=SensorThreshold.Severity.WARNING).count()
    health_score = 100 - (critical_count * 10) - (warning_count * 3)
    health_score = max(0, min(100, health_score))

    # Sensor counts
    total_sensors = sensors.count()
    online_sensors = sensors.filter(status=Sensor.Status.ACTIVE).count()
    offline_sensors = total_sensors - online_sensors

    # KPIs (using latest telemetry averages)
    # Production Rate KPI
    prod_sensors = sensors.filter(category__name='Production Rate')
    prod_avg = Telemetry.objects.filter(sensor__in=prod_sensors).order_by('-timestamp')[:5].aggregate(Avg('value'))['value__avg'] or 118.5

    # Energy Usage KPI
    energy_sensors = sensors.filter(category__name='Power Consumption')
    energy_avg = Telemetry.objects.filter(sensor__in=energy_sensors).order_by('-timestamp')[:5].aggregate(Avg('value'))['value__avg'] or 34.2

    # Top Alarms / Events
    recent_alarms = Alarm.objects.all().order_by('-triggered_at')[:10]
    
    # Dynamic Plant Divisions list
    divisions = PlantDivision.objects.annotate(
        sensor_count=Count('sensors'),
        alarm_count=Count('sensors__alarms', filter=Q(sensors__alarms__status=Alarm.Status.ACTIVE))
    )

    return render(request, 'pages/dashboard_live.html', {
        'health_score': health_score,
        'total_sensors_count': total_sensors,
        'online_sensors_count': online_sensors,
        'offline_sensors_count': offline_sensors,
        'active_alerts_count': active_alarms.count(),
        'production_kpi': prod_avg,
        'energy_kpi': energy_avg,
        'recent_alerts': recent_alarms,
        'divisions': divisions,
        'user': request.user
    })

# 6. Generic Plant Division Dashboard
@login_required(login_url='login')
def division_dashboard(request, code):
    division = get_object_or_404(PlantDivision, code=code.upper())
    sensors = Sensor.objects.filter(division=division)
    active_alarms = Alarm.objects.filter(sensor__in=sensors, status=Alarm.Status.ACTIVE)
    
    # Fetch latest readings for each sensor in this division
    latest_readings = []
    for s in sensors:
        latest_r = Telemetry.objects.filter(sensor=s).order_by('-timestamp').first()
        latest_readings.append({
            'sensor': s,
            'value': latest_r.value if latest_r else 0.0,
            'timestamp': latest_r.timestamp if latest_r else None
        })

    # Pick top 3 sensors to plot on a line chart
    top_3_sensors = sensors[:3]
    chart_data_sets = []
    chart_labels = []
    
    time_24h = timezone.now() - timedelta(hours=24)
    for idx, s in enumerate(top_3_sensors):
        readings = Telemetry.objects.filter(sensor=s, timestamp__gte=time_24h).order_by('timestamp')[:30]
        if readings.exists():
            if not chart_labels:
                chart_labels = [r.timestamp.strftime('%H:%M') for r in readings]
            chart_data_sets.append({
                'label': f"{s.name} ({s.unit})",
                'data': [r.value for r in readings],
                'id': s.sensor_id
            })

    return render(request, 'pages/division_dashboard.html', {
        'division': division,
        'sensors': latest_readings,
        'active_alarms': active_alarms,
        'chart_labels': chart_labels,
        'chart_data_sets': chart_data_sets,
        'user': request.user
    })

# 7. Historical Trends
@login_required(login_url='login')
def historical_trends(request):
    sensors = Sensor.objects.all()
    selected_sensor_id = request.GET.get('sensor_id')
    if selected_sensor_id:
        selected_sensor = get_object_or_404(Sensor, sensor_id=selected_sensor_id)
    else:
        selected_sensor = Sensor.objects.filter(sensor_id='BF_PRESS_01').first() or sensors.first()
        if not selected_sensor:
            raise Http404("No sensors found in the database.")

    # Date range filters
    now = timezone.now()
    range_param = request.GET.get('range', '24h')
    
    if range_param == '1h':
        start_time = now - timedelta(hours=1)
    elif range_param == '7d':
        start_time = now - timedelta(days=7)
    elif range_param == '30d':
        start_time = now - timedelta(days=30)
    else: # default 24h
        start_time = now - timedelta(hours=24)
        
    readings = Telemetry.objects.filter(
        sensor=selected_sensor,
        timestamp__gte=start_time
    ).order_by('timestamp')

    # Downsample if dense data (e.g. limit to 200 points for Chart.js)
    r_count = readings.count()
    if r_count > 200:
        step = r_count // 200
        readings = [readings[i] for i in range(0, r_count, step)]

    chart_labels = [r.timestamp.strftime('%m-%d %H:%M') for r in readings]
    chart_data = [r.value for r in readings]

    return render(request, 'pages/trends.html', {
        'sensors': sensors,
        'selected_sensor': selected_sensor,
        'range': range_param,
        'chart_labels': chart_labels,
        'chart_data': chart_data,
        'user': request.user
    })

# 8. Analytics View
@login_required(login_url='login')
def analytics_view(request):
    sensors = Sensor.objects.all()
    analytics_data = []
    
    start_time = timezone.now() - timedelta(days=7)
    
    # Calculate stats
    for sensor in sensors[:20]: # limit to 20 for page load performance
        stats = Telemetry.objects.filter(
            sensor=sensor,
            timestamp__gte=start_time
        ).aggregate(
            avg_val=Avg('value'),
            max_val=Max('value'),
            min_val=Min('value'),
            std_val=StdDev('value')
        )
        
        alert_count = Alarm.objects.filter(sensor=sensor, triggered_at__gte=start_time).count()

        analytics_data.append({
            'sensor': sensor,
            'avg': stats['avg_val'] or 0.0,
            'max': stats['max_val'] or 0.0,
            'min': stats['min_val'] or 0.0,
            'std': stats['std_val'] or 0.0,
            'alerts': alert_count
        })

    # Energy utilization
    energy_sensors = Sensor.objects.filter(category__name='Power Consumption')[:5]
    energy_consumers = []
    for s in energy_sensors:
        avg_val = Telemetry.objects.filter(sensor=s, timestamp__gte=start_time).aggregate(Avg('value'))['value__avg'] or 0.0
        energy_consumers.append({
            'name': s.name,
            'value': avg_val,
            'unit': s.unit
        })

    # Alarm frequencies
    top_alarms = Alarm.objects.values('sensor__name').annotate(count=Count('id')).order_by('-count')[:5]

    return render(request, 'pages/analytics.html', {
        'analytics_data': analytics_data,
        'energy_consumers': energy_consumers,
        'top_alarms': top_alarms,
        'user': request.user
    })

# 9. Executive Dashboard
@login_required(login_url='login')
def executive_dashboard(request):
    # Overall metrics
    plant_efficiency = 94.2
    
    prod_sensors = Sensor.objects.filter(category__name='Production Rate')
    prod_total = Telemetry.objects.filter(sensor__in=prod_sensors).order_by('-timestamp')[:10].aggregate(Avg('value'))['value__avg'] or 120.4
    
    energy_sensors = Sensor.objects.filter(category__name='Power Consumption')
    energy_total = Telemetry.objects.filter(sensor__in=energy_sensors).order_by('-timestamp')[:10].aggregate(Avg('value'))['value__avg'] or 240.5

    critical_incidents = Alarm.objects.filter(threshold__severity=SensorThreshold.Severity.CRITICAL, status=Alarm.Status.ACTIVE).count()

    # Renders executive dashboard
    return render(request, 'pages/executive_dashboard.html', {
        'plant_efficiency': plant_efficiency,
        'production_kpi': prod_total,
        'energy_kpi': energy_total,
        'critical_incidents': critical_incidents,
        'user': request.user
    })

# 10. Reports Page with CSV Export
@login_required(login_url='login')
def reports_view(request):
    if request.method == 'POST' or request.GET.get('export') == 'csv':
        report_type = request.POST.get('report_type') or request.GET.get('report_type', 'alarms')
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{report_type}_report_{timezone.now().strftime("%Y%m%d")}.csv"'
        
        writer = csv.writer(response)
        
        if report_type == 'alarms':
            writer.writerow(['Alarm ID', 'Sensor Tag', 'Sensor Name', 'Triggered Value', 'Severity', 'Status', 'Triggered At', 'Resolved At'])
            alarms = Alarm.objects.all().order_by('-triggered_at')[:5000]
            for a in alarms:
                writer.writerow([
                    a.id,
                    a.sensor.sensor_id,
                    a.sensor.name,
                    a.value,
                    a.threshold.severity if a.threshold else 'N/A',
                    a.get_status_display(),
                    a.triggered_at.strftime('%Y-%m-%d %H:%M:%S'),
                    a.resolved_at.strftime('%Y-%m-%d %H:%M:%S') if a.resolved_at else 'Active'
                ])
        elif report_type == 'sensor_performance':
            writer.writerow(['Sensor Tag', 'Sensor Name', 'Division', 'Status', 'Total Readings Logged', 'Active Alarms Count'])
            sensors = Sensor.objects.all()
            for s in sensors:
                writer.writerow([
                    s.sensor_id,
                    s.name,
                    s.division.name if s.division else 'N/A',
                    s.get_status_display(),
                    s.telemetries.count(),
                    s.alarms.filter(status=Alarm.Status.ACTIVE).count()
                ])
        else: # Telemetry reports (Daily/Weekly/Monthly)
            days = 1 if report_type == 'daily' else 7 if report_type == 'weekly' else 30
            writer.writerow(['Reading ID', 'Sensor Tag', 'Sensor Name', 'Value', 'Unit', 'Timestamp'])
            start_time = timezone.now() - timedelta(days=days)
            readings = Telemetry.objects.filter(timestamp__gte=start_time).order_by('-timestamp')[:10000]
            for r in readings:
                writer.writerow([
                    r.id,
                    r.sensor.sensor_id,
                    r.sensor.name,
                    r.value,
                    r.sensor.unit,
                    r.timestamp.strftime('%Y-%m-%d %H:%M:%S')
                ])
                
        return response

    return render(request, 'pages/reports.html', {
        'user': request.user
    })

# 11. Sensor Registry CRUD & Paginated Table
@login_required(login_url='login')
def sensor_management(request):
    sensors_list = Sensor.objects.all().order_by('sensor_id')
    
    # Search / Filters
    search_q = request.GET.get('search', '')
    if search_q:
        sensors_list = sensors_list.filter(name__icontains=search_q) | sensors_list.filter(sensor_id__icontains=search_q)

    div_filter = request.GET.get('division', '')
    if div_filter:
        sensors_list = sensors_list.filter(division__code=div_filter)

    # Permission check
    can_edit = request.user.is_engineer_role

    if request.method == 'POST' and can_edit:
        action_type = request.POST.get('action_type')
        
        if action_type == 'create':
            sensor_id = request.POST.get('sensor_id')
            name = request.POST.get('name')
            div_code = request.POST.get('division')
            unit = request.POST.get('unit')
            status_val = request.POST.get('status')
            desc = request.POST.get('description')
            
            div = PlantDivision.objects.filter(code=div_code).first()
            
            if Sensor.objects.filter(sensor_id=sensor_id).exists():
                messages.error(request, f"Sensor ID '{sensor_id}' already exists.")
            else:
                Sensor.objects.create(
                    sensor_id=sensor_id,
                    name=name,
                    division=div,
                    unit=unit,
                    location=div.name if div else "Blast Furnace",
                    status=status_val,
                    description=desc
                )
                messages.success(request, f"Sensor '{name}' registered successfully.")
                return redirect('sensor_management')
                
        elif action_type == 'delete':
            sensor_id = request.POST.get('sensor_id')
            sensor_to_del = get_object_or_404(Sensor, sensor_id=sensor_id)
            sensor_to_del.delete()
            messages.success(request, f"Sensor '{sensor_id}' deleted successfully.")
            return redirect('sensor_management')

    # Get recent value map
    latest_vals = {}
    for s in sensors_list[:100]:  # limit for grid performance
        latest_r = Telemetry.objects.filter(sensor=s).order_by('-timestamp').first()
        latest_vals[s.sensor_id] = {
            'value': latest_r.value if latest_r else 0.0,
            'timestamp': latest_r.timestamp if latest_r else None
        }

    divisions = PlantDivision.objects.all()

    return render(request, 'pages/sensors.html', {
        'sensors': sensors_list[:100], # pagination mock limit
        'latest_vals': latest_vals,
        'divisions': divisions,
        'can_edit': can_edit,
        'sensor_statuses': Sensor.Status.choices,
        'sensor_types': Sensor.Type.choices,
        'user': request.user
    })

# 12. Alarms view
@login_required(login_url='login')
def alerts_view(request):
    if request.method == 'POST':
        alarm_id = request.POST.get('alert_id')
        action_val = request.POST.get('action')
        alarm = get_object_or_404(Alarm, id=alarm_id)
        
        if action_val == 'acknowledge' and request.user.is_operator_role:
            alarm.status = Alarm.Status.ACKNOWLEDGED
            alarm.acknowledged_at = timezone.now()
            alarm.acknowledged_by = request.user
            alarm.save()
            messages.success(request, f"Alarm {alarm.id} acknowledged successfully.")
        elif action_val == 'resolve' and request.user.is_operator_role:
            alarm.status = Alarm.Status.RESOLVED
            alarm.resolved_at = timezone.now()
            alarm.save()
            messages.success(request, f"Alarm {alarm.id} resolved successfully.")
        else:
            messages.error(request, "Insufficient permission to modify alarm status.")
            
        return redirect('alerts_view')

    active = Alarm.objects.filter(status=Alarm.Status.ACTIVE).order_by('-triggered_at')
    ack = Alarm.objects.filter(status=Alarm.Status.ACKNOWLEDGED).order_by('-triggered_at')
    resolved = Alarm.objects.filter(status=Alarm.Status.RESOLVED).order_by('-triggered_at')[:50]

    return render(request, 'pages/alerts.html', {
        'active_alerts': active,
        'acknowledged_alerts': ack,
        'resolved_alerts': resolved,
        'user': request.user
    })

# 13. System Health
@login_required(login_url='login')
def system_health(request):
    health = SystemHealth.objects.order_by('-timestamp').first()
    if not health:
        health = SystemHealth.objects.create(
            db_status="Online",
            telemetry_service="Online",
            alert_engine="Online",
            api_status="Online",
            bg_tasks="Running"
        )
    return render(request, 'pages/system_health.html', {
        'health': health,
        'user': request.user
    })

# REST API view for offline AI Plant Assistant
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ai_assistant_view(request):
    question = request.data.get('question', '')
    if not question:
        return Response({'response': 'Please ask a valid question.'}, status=400)
    response_text = analyze_plant_data(question)
    return Response({'response': response_text})

# 14. Health Check Endpoint
def health_check(request):
    from django.db import connection
    try:
        connection.ensure_connection()
        return HttpResponse("OK", status=200)
    except Exception as e:
        return HttpResponse(f"Database Connection Failed: {e}", status=503)
