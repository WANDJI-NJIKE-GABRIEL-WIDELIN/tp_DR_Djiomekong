from django.urls import path
from . import views

app_name = 'attendance'

urlpatterns = [
    # Student Attendance URLs
    path('mark/', views.mark_attendance, name='mark_attendance'),
    path('report/', views.attendance_report, name='attendance_report'),
    path('student/<int:student_id>/', views.student_attendance_detail, name='student_attendance'),
    path('class/<int:class_id>/summary/', views.class_attendance_summary, name='class_summary'),
    
    # Teacher Attendance URLs
    path('teacher/', views.teacher_attendance, name='teacher_attendance'),
]

