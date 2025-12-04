from django.urls import path
from . import views

app_name = 'finance'

urlpatterns = [
    # Dashboard
    path('', views.finance_dashboard, name='dashboard'),
    
    # Fee Management
    path('fee-structures/', views.fee_structure_list, name='fee_structure_list'),
    path('students/<int:student_id>/fees/', views.student_fees, name='student_fees'),
    
    # Payments
    path('payments/', views.payment_list, name='payment_list'),
    path('payments/record/', views.record_payment, name='record_payment'),
    path('payments/<int:payment_id>/receipt/', views.generate_receipt, name='generate_receipt'),
    
    # Payment Plans
    path('payment-plans/', views.payment_plan_list, name='payment_plan_list'),
    path('payment-plans/create/<int:student_id>/', views.create_payment_plan, name='create_payment_plan'),
]
