from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Admin interface for viewing audit logs"""
    
    list_display = [
        'timestamp',
        'username',
        'action',
        'description',
        'ip_address',
        'success'
    ]
    
    list_filter = [
        'action',
        'success',
        'timestamp',
    ]
    
    search_fields = [
        'username',
        'description',
        'ip_address',
        'model_name',
    ]
    
    readonly_fields = [
        'user',
        'username',
        'action',
        'model_name',
        'object_id',
        'description',
        'changes',
        'timestamp',
        'ip_address',
        'user_agent',
        'request_path',
        'request_method',
        'success',
        'error_message',
    ]
    
    date_hierarchy = 'timestamp'
    
    def has_add_permission(self, request):
        """Prevent manual creation of audit logs"""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Only superusers can delete audit logs"""
        return request.user.is_superuser
    
    def has_change_permission(self, request, obj=None):
        """Logs are read-only"""
        return False
