from django.urls import path
from . import views

app_name = 'assessment'

urlpatterns = [
    # Assessment URLs
    path('list/', views.assessment_list, name='assessment_list'),
    path('create/', views.create_assessment, name='create_assessment'),
    path('submit-grades/', views.submit_grades, name='submit_grades'),
    path('student/<int:student_id>/', views.student_grades, name='student_grades'),
    
    # Report Card URLs
    path('report-card/generate/', views.generate_report_card, name='generate_report_card'),
    path('report-card/list/', views.report_card_list, name='report_card_list'),
    path('report-card/<int:report_card_id>/', views.view_report_card, name='view_report_card'),
    path('report-card/<int:report_card_id>/publish/', views.publish_report_card, name='publish_report_card'),
    
    # Analytics
    path('analytics/', views.assessment_analytics, name='assessment_analytics'),
]

