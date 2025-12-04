from django.urls import path
from . import views

app_name = 'timetable'

urlpatterns = [
    path('manage/', views.timetable_list, name='timetable_list'),
    path('create/', views.create_timetable_entry, name='create_timetable_entry'),
    path('delete/<int:entry_id>/', views.delete_timetable_entry, name='delete_timetable_entry'),
    path('class/<int:class_id>/', views.class_timetable, name='class_timetable'),
    path('teacher/<int:teacher_id>/', views.teacher_timetable, name='teacher_timetable'),
    path('my/', views.teacher_timetable, name='my_timetable'),  # Reuse teacher view for "my timetable"
]

