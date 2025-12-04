from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class AuditLog(models.Model):
    """
    Comprehensive audit trail for all critical actions in the system.
    Tracks who did what, when, and from where.
    """
    
    # Action Categories
    ACTION_CHOICES = [
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
        ('LOGIN_FAILED', 'Login Failed'),
        ('PASSWORD_CHANGE', 'Password Change'),
        ('ASSESSMENT_CREATED', 'Assessment Created'),
        ('GRADE_MODIFIED', 'Grade Modified'),
        ('STUDENT_CREATED', 'Student Created'),
        ('STUDENT_MODIFIED', 'Student Modified'),
        ('ATTENDANCE_MARKED', 'Attendance Marked'),
        ('REPORT_GENERATED', 'Report Generated'),
        ('PERMISSION_DENIED', 'Permission Denied'),
        ('DATA_EXPORT', 'Data Export'),
        ('CONFIG_CHANGE', 'Configuration Change'),
        ('OTHER', 'Other'),
    ]
    
    # Who performed the action
    user = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True,
        related_name='audit_logs',
        help_text="User who performed the action"
    )
    username = models.CharField(
        max_length=150,
        help_text="Username preserved even if user is deleted"
    )
    
    # What action was performed
    action = models.CharField(
        max_length=50,
        choices=ACTION_CHOICES,
        db_index=True,
        help_text="Type of action performed"
    )
    model_name = models.CharField(
        max_length=100,
        blank=True,
        help_text="Model affected by the action"
    )
    object_id = models.CharField(
        max_length=100,
        blank=True,
        help_text="ID of the object affected"
    )
    description = models.TextField(
        help_text="Human-readable description of the action"
    )
    
    # Changes made (stores before/after as JSON)
    changes = models.JSONField(
        null=True,
        blank=True,
        help_text="JSON object containing before/after values"
    )
    
    # When and where
    timestamp = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        help_text="When the action occurred"
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address of the client"
    )
    user_agent = models.TextField(
        blank=True,
        help_text="Browser user agent string"
    )
    
    # Request context
    request_path = models.CharField(
        max_length=500,
        blank=True,
        help_text="URL path of the request"
    )
    request_method = models.CharField(
        max_length=10,
        blank=True,
        help_text="HTTP method (GET, POST, etc.)"
    )
    
    # Status
    success = models.BooleanField(
        default=True,
        help_text="Whether the action succeeded"
    )
    error_message = models.TextField(
        blank=True,
        help_text="Error message if action failed"
    )
    
    class Meta:
        verbose_name = "Audit Log"
        verbose_name_plural = "Audit Logs"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['-timestamp']),
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['action', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.username} - {self.action} - {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
    
    @property
    def action_display(self):
        """Get human-readable action name"""
        return dict(self.ACTION_CHOICES).get(self.action, self.action)
