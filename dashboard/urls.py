from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing_page, name='landing'),
    path('home/', views.dashboard_live, name='home'),  # map home to main dashboard
    path('dashboard/', views.dashboard_live, name='dashboard'),
    path('sensors/', views.sensor_management, name='sensor_management'),
    path('trends/', views.historical_trends, name='trends'),
    path('alerts/', views.alerts_view, name='alerts_view'),
    path('analytics/', views.analytics_view, name='analytics_view'),
    path('division/<str:code>/', views.division_dashboard, name='division_dashboard'),
    path('executive/', views.executive_dashboard, name='executive_dashboard'),
    path('reports/', views.reports_view, name='reports_view'),
    path('system_health/', views.system_health, name='system_health'),
    path('profile/', views.user_profile, name='user_profile'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('health/', views.health_check, name='health_check'),
]
