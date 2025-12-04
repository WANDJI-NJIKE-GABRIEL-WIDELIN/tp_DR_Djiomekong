from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    # Main dashboard
    path('dashboard/', views.analytics_dashboard, name='dashboard'),
    
    # Detailed reports
    path('academic-performance/', views.academic_performance, name='academic_performance'),
    path('attendance-stats/', views.attendance_stats, name='attendance_stats'),
    
    # New BI features
    path('predictive-analytics/', views.predictive_analytics, name='predictive_analytics'),
    path('alerts-center/', views.alerts_center, name='alerts_center'),
    path('export-report/<str:report_type>/', views.export_report, name='export_report'),
]
