from django.urls import path
from . import views

app_name = 'parent_portal'

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('child/<int:student_id>/', views.child_dashboard, name='child_dashboard'),
    path('child/<int:student_id>/attendance/', views.child_attendance, name='child_attendance'),
    path('child/<int:student_id>/results/', views.child_results, name='child_results'),
    path('child/<int:student_id>/timetable/', views.child_timetable, name='child_timetable'),
]

