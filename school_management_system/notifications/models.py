from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class NotificationTemplate(models.Model):
    """
    Reusable email/SMS templates for various notifications.
    Supports variable substitution like {student_name}, {amount}, etc.
    """
    TYPE_CHOICES = [
        ('email', 'Email Only'),
        ('sms', 'SMS Only'),
        ('both', 'Both Email & SMS'),
    ]
    
    CATEGORY_CHOICES = [
        ('absence', 'Absence Alert'),
        ('grade', 'Grade Update'),
        ('fee', 'Fee Reminder'),
        ('event', 'Event Announcement'),
        ('general', 'General'),
    ]
    
    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="Internal template name"
    )
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default='general'
    )
    type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default='email'
    )
    
    # Email fields
    subject = models.CharField(
        max_length=200,
        blank=True,
        help_text="Email subject line (for email type)"
    )
    email_body = models.TextField(
        blank=True,
        help_text="Email body template with variables"
    )
    
    # SMS field
    sms_body = models.TextField(
        blank=True,
        max_length=500,
        help_text="SMS message template (max 500 chars)"
    )
    
    # Available variables for substitution
    available_variables = models.JSONField(
        default=list,
        help_text="List of available variables, e.g., ['student_name', 'amount']"
    )
    
    # Metadata
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Notification Template"
        verbose_name_plural = "Notification Templates"
        ordering = ['category', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.get_type_display()})"
    
    def render(self, context_dict):
        """Render template with provided context variables"""
        rendered = {}
        
        if self.type in ['email', 'both']:
            rendered['subject'] = self.subject.format(**context_dict)
            rendered['email_body'] = self.email_body.format(**context_dict)
        
        if self.type in ['sms', 'both']:
            rendered['sms_body'] = self.sms_body.format(**context_dict)
        
        return rendered


class NotificationLog(models.Model):
    """
    Track all sent notifications for audit and debugging.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('sent', 'Sent Successfully'),
        ('failed', 'Failed'),
        ('bounced', 'Bounced'),
    ]
    
    # Recipient info
    recipient = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='received_notifications'
    )
    recipient_email = models.EmailField(blank=True)
    recipient_phone = models.CharField(max_length=20, blank=True)
    
    # Notification details
    template = models.ForeignKey(
        NotificationTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    type = models.CharField(
        max_length=20,
        choices=[
            ('email', 'Email'),
            ('sms', 'SMS'),
        ]
    )
    
    # Content (stored for audit)
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    
    # Status tracking
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    
    # Error tracking
    error_message = models.TextField(blank=True)
    retry_count = models.IntegerField(default=0)
    
    # External provider info
    provider = models.CharField(
        max_length=50,
        blank=True,
        help_text="Email provider (SMTP) or SMS provider (Twilio)"
    )
    external_id = models.CharField(
        max_length=200,
        blank=True,
        help_text="Provider's message ID"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Notification Log"
        verbose_name_plural = "Notification Logs"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['recipient', '-created_at']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.get_type_display()} to {self.recipient_email or self.recipient_phone} - {self.status}"


class UserNotificationPreference(models.Model):
    """
    User preferences for receiving notifications.
    """
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='notification_preferences'
    )
    
    # General preferences
    email_enabled = models.BooleanField(
        default=True,
        help_text="Receive email notifications"
    )
    sms_enabled = models.BooleanField(
        default=True,
        help_text="Receive SMS notifications"
    )
    
    # Category preferences
    absence_alerts = models.BooleanField(
        default=True,
        help_text="Student absence notifications"
    )
    grade_updates = models.BooleanField(
        default=True,
        help_text="Grade publication notifications"
    )
    fee_reminders = models.BooleanField(
        default=True,
        help_text="Fee payment reminders"
    )
    event_announcements = models.BooleanField(
        default=True,
        help_text="School event announcements"
    )
    general_announcements = models.BooleanField(
        default=True,
        help_text="General school communications"
    )
    
    # Contact info
    alternate_email = models.EmailField(
        blank=True,
        help_text="Additional email address"
    )
    alternate_phone = models.CharField(
        max_length=20,
        blank=True,
        help_text="Additional phone number for SMS"
    )
    
    # Timing preferences
    quiet_hours_start = models.TimeField(
        null=True,
        blank=True,
        help_text="Don't send notifications after this time"
    )
    quiet_hours_end = models.TimeField(
        null=True,
        blank=True,
        help_text="Resume notifications after this time"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Notification Preference"
        verbose_name_plural = "Notification Preferences"
    
    def __str__(self):
        return f"{self.user.username} - Preferences"
    
    def can_send_notification(self, notification_type, category):
        """Check if notification can be sent based on preferences"""
        # Check type enabled
        if notification_type == 'email' and not self.email_enabled:
            return False
        if notification_type == 'sms' and not self.sms_enabled:
            return False
        
        # Check category enabled
        category_map = {
            'absence': self.absence_alerts,
            'grade': self.grade_updates,
            'fee': self.fee_reminders,
            'event': self.event_announcements,
            'general': self.general_announcements,
        }
        
        if category in category_map and not category_map[category]:
            return False
        
        # Check quiet hours
        if self.quiet_hours_start and self.quiet_hours_end:
            current_time = timezone.now().time()
            if self.quiet_hours_start <= current_time <= self.quiet_hours_end:
                return False
        
        return True


class ScheduledNotification(models.Model):
    """
    Queue for scheduled notifications to be sent later.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    template = models.ForeignKey(NotificationTemplate, on_delete=models.CASCADE)
    
    # Scheduling
    scheduled_time = models.DateTimeField(
        help_text="When to send this notification"
    )
    
    # Template context
    context_data = models.JSONField(
        help_text="Variables to render in template"
    )
    
    # Status
    is_sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    
    # Related log
    notification_log = models.ForeignKey(
        NotificationLog,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Scheduled Notification"
        verbose_name_plural = "Scheduled Notifications"
        ordering = ['scheduled_time']
        indexes = [
            models.Index(fields=['scheduled_time', 'is_sent']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.template.name} at {self.scheduled_time}"
