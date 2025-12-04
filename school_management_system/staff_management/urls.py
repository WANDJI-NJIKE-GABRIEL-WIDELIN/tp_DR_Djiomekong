from django.urls import path
from . import views

app_name = 'staff_management'

urlpatterns = [
    path('', views.staff_list, name='staff_list'),
    path('leave/', views.leave_list, name='leave_list'),
    path('leave/apply/', views.apply_leave, name='apply_leave'),
    path('leave/approve/<int:leave_id>/', views.approve_leave, name='approve_leave'),
    path('payroll/', views.payroll_list, name='payroll_list'),
    path('payroll/generate/', views.generate_payroll, name='generate_payroll'),
]

