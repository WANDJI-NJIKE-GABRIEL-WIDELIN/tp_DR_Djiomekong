from django.contrib import admin
from .models import (
    NotificationTemplate,
    NotificationLog,
    UserNotificationPreference,
    ScheduledNotification
)


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    """Admin interface for notification templates"""
    
    list_display = [
        'name',
        'category',
        'type',
        'is_active',
        'created_at'
    ]
    
    list_filter = [
        'category',
        'type',
        'is_active'
    ]
    
    search_fields = [
        'name',
        'subject',
        'email_body',
        'sms_body'
    ]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'category', 'type', 'is_active')
        }),
        ('Email Template', {
            'fields': ('subject', 'email_body'),
            'classes': ('collapse',)
        }),
        ('SMS Template', {
            'fields': ('sms_body',),
            'classes': ('collapse',)
        }),
        ('Variables', {
            'fields': ('available_variables',),
            'description': 'List of variables that can be used in templates'
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    """Admin interface for notification logs"""
    
    list_display = [
        'created_at',
        'recipient',
        'type',
        'subject',
        'status',
        'sent_at'
    ]
    
    list_filter = [
        'type',
        'status',
        'created_at',
        'provider'
    ]
    
    search_fields = [
        'recipient__username',
        'recipient_email',
        'recipient_phone',
        'subject',
        'message'
    ]
    
    readonly_fields = [
        'recipient',
        'template',
        'type',
        'subject',
        'message',
        'status',
        'sent_at',
        'error_message',
        'provider',
        'external_id',
        'created_at'
    ]
    
    date_hierarchy = 'created_at'
    
    def has_add_permission(self, request):
        """Prevent manual creation"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Read-only logs"""
        return False


@admin.register(UserNotificationPreference)
class UserNotificationPreferenceAdmin(admin.ModelAdmin):
    """Admin interface for user notification preferences"""
    
    list_display = [
        'user',
        'email_enabled',
        'sms_enabled',
        'absence_alerts',
        'grade_updates',
        'fee_reminders'
    ]
    
    list_filter = [
        'email_enabled',
        'sms_enabled',
        'absence_alerts',
        'grade_updates',
        'fee_reminders'
    ]
    
    search_fields = [
        'user__username',
        'user__email',
        'alternate_email'
    ]
    
    fieldsets = (
        ('User', {
            'fields': ('user',)
        }),
        ('General Preferences', {
            'fields': ('email_enabled', 'sms_enabled')
        }),
        ('Category Preferences', {
            'fields': (
                'absence_alerts',
                'grade_updates',
                'fee_reminders',
                'event_announcements',
                'general_announcements'
            )
        }),
        ('Contact Information', {
            'fields': ('alternate_email', 'alternate_phone')
        }),
        ('Timing', {
            'fields': ('quiet_hours_start', 'quiet_hours_end'),
            'classes': ('collapse',)
        }),
    )
    
    raw_id_fields = ['user']


@admin.register(ScheduledNotification)
class ScheduledNotificationAdmin(admin.ModelAdmin):
    """Admin interface for scheduled notifications"""
    
    list_display = [
        'user',
        'template',
        'scheduled_time',
        'is_sent',
        'sent_at'
    ]
    
    list_filter = [
        'is_sent',
        'scheduled_time',
        'template__category'
    ]
    
    search_fields = [
        'user__username',
        'template__name'
    ]
    
    raw_id_fields = ['user', 'template', 'notification_log']
    
    readonly_fields = ['sent_at', 'notification_log']
    
    date_hierarchy = 'scheduled_time'
