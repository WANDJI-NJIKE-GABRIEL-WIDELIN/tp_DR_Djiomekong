from django.contrib import admin
from .models import FeeStructure, Concession, PaymentPlan, Payment, PaymentReminder


@admin.register(FeeStructure)
class FeeStructureAdmin(admin.ModelAdmin):
    """Admin interface for fee structures"""
    
    list_display = [
        'name',
        'class_level',
        'academic_year',
        'total_fee',
        'allows_installments',
        'is_active'
    ]
    
    list_filter = [
        'academic_year',
        'allows_installments',
        'is_active',
        'class_level__class_level'
    ]
    
    search_fields = [
        'name',
        'academic_year'
    ]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'class_level', 'academic_year')
        }),
        ('Fee Components', {
            'fields': (
                'tuition_fee',
                'library_fee',
                'lab_fee',
                'sports_fee',
                'transport_fee',
                'other_fees'
            )
        }),
        ('Payment Options', {
            'fields': ('allows_installments', 'max_installments')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Concession)
class ConcessionAdmin(admin.ModelAdmin):
    """Admin interface for fee concessions"""
    
    list_display = [
        'student',
        'concession_type',
        'percentage',
        'fixed_amount',
        'academic_year',
        'approved_by',
        'is_active'
    ]
    
    list_filter = [
        'concession_type',
        'academic_year',
        'is_active'
    ]
    
    search_fields = [
        'student__user_profile__user__first_name',
        'student__user_profile__user__last_name',
        'reason'
    ]
    
    raw_id_fields = ['student', 'approved_by']


@admin.register(PaymentPlan)
class PaymentPlanAdmin(admin.ModelAdmin):
    """Admin interface for payment plans"""
    
    list_display = [
        'student',
        'academic_year',
        'total_amount',
        'amount_paid',
        'balance',
        'paid_installments',
        'number_of_installments',
        'next_due_date',
        'is_completed',
        'is_overdue'
    ]
    
    list_filter = [
        'academic_year',
        'is_completed',
        'next_due_date'
    ]
    
    search_fields = [
        'student__user_profile__user__first_name',
        'student__user_profile__user__last_name'
    ]
    
    raw_id_fields = ['student', 'fee_structure']
    
    readonly_fields = ['balance', 'is_overdue', 'created_at']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            'student__user_profile__user',
            'fee_structure'
        )


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """Admin interface for payments"""
    
    list_display = [
        'receipt_number',
        'student',
        'amount',
        'payment_method',
        'payment_status',
        'payment_date',
        'received_by'
    ]
    
    list_filter = [
        'payment_status',
        'payment_method',
        'payment_date'
    ]
    
    search_fields = [
        'receipt_number',
        'transaction_id',
        'student__user_profile__user__first_name',
        'student__user_profile__user__last_name'
    ]
    
    raw_id_fields = ['student', 'payment_plan', 'received_by']
    
    readonly_fields = [
        'transaction_id',
        'receipt_number',
        'created_at',
        'gateway_transaction_id',
        'gateway_response'
    ]
    
    fieldsets = (
        ('Payment Information', {
            'fields': (
                'student',
                'payment_plan',
                'amount',
                'payment_method',
                'payment_status'
            )
        }),
        ('Transaction Details', {
            'fields': (
                'transaction_id',
                'receipt_number',
                'payment_date',
                'received_by'
            )
        }),
        ('Gateway Information', {
            'fields': (
                'gateway_transaction_id',
                'gateway_response'
            ),
            'classes': ('collapse',)
        }),
        ('Additional Info', {
            'fields': ('description', 'notes')
        }),
    )
    
    date_hierarchy = 'payment_date'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            'student__user_profile__user',
            'payment_plan',
            'received_by'
        )


@admin.register(PaymentReminder)
class PaymentReminderAdmin(admin.ModelAdmin):
    """Admin interface for payment reminders"""
    
    list_display = [
        'payment_plan',
        'reminder_type',
        'sent_via',
        'notification_status',
        'sent_at'
    ]
    
    list_filter = [
        'reminder_type',
        'sent_via',
        'notification_status',
        'sent_at'
    ]
    
    search_fields = [
        'payment_plan__student__user_profile__user__first_name',
        'payment_plan__student__user_profile__user__last_name'
    ]
    
    raw_id_fields = ['payment_plan']
    
    readonly_fields = ['sent_at']
    
    date_hierarchy = 'sent_at'
