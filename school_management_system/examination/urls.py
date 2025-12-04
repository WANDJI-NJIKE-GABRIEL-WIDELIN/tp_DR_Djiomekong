from django.urls import path
from . import views

app_name = 'examination'

urlpatterns = [
    path('list/', views.exam_list, name='exam_list'),
    path('create/', views.create_exam, name='create_exam'),
    path('<int:exam_id>/schedule/', views.exam_schedule_list, name='exam_schedule_list'),
    path('<int:exam_id>/schedule/add/', views.create_exam_schedule, name='create_exam_schedule'),
    path('<int:exam_id>/generate-tickets/', views.generate_hall_tickets, name='generate_hall_tickets'),
    path('hall-ticket/<int:ticket_id>/', views.view_hall_ticket, name='view_hall_ticket'),
    path('my-tickets/', views.my_hall_tickets, name='my_hall_tickets'),
]

