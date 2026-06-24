from django.urls import path, include
from rest_framework.routers import DefaultRouter
from accounts.views import UserViewSet, RegisterView
from sensors.views import SensorViewSet
from telemetry.views import (
    TelemetryReadingViewSet, BlastPressureViewSet, BlastFlowViewSet,
    TemperatureViewSet, CppPciWeightsViewSet, PressViewSet, get_latest_industrial_data
)
from alerts.views import AlertRuleViewSet, AlertViewSet
from analytics.views import SystemStatusMetricsView
from dashboard.views import ai_assistant_view
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'sensors', SensorViewSet, basename='sensor')
router.register(r'telemetry', TelemetryReadingViewSet, basename='telemetry')
router.register(r'blast-pressure', BlastPressureViewSet, basename='blast-pressure')
router.register(r'blast-flow', BlastFlowViewSet, basename='blast-flow')
router.register(r'temperature', TemperatureViewSet, basename='temperature')
router.register(r'cpp-pci-weights', CppPciWeightsViewSet, basename='cpp-pci-weights')
router.register(r'press', PressViewSet, basename='press')
router.register(r'alert-rules', AlertRuleViewSet, basename='alert-rule')
router.register(r'alerts', AlertViewSet, basename='alert')

urlpatterns = [
    # API endpoints
    path('', include(router.urls)),
    path('register/', RegisterView.as_view(), name='api-register'),
    path('latest-telemetry/', get_latest_industrial_data, name='latest-telemetry'),
    path('analytics/status/', SystemStatusMetricsView.as_view(), name='analytics-status'),
    path('assistant/', ai_assistant_view, name='ai-assistant'),
    
    # OpenAPI Swagger Docs
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]
