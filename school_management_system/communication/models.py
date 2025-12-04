from django.db import models
from django.contrib.auth.models import User


MESSAGE_PRIORITY = (
    ('low', 'Basse'),
    ('normal', 'Normale'),
    ('high', 'Haute'),
    ('urgent', 'Urgent'),
)

NOTIFICATION_TYPES = (
    ('academic', 'Académique'),
    ('attendance', 'Présence'),
    ('fee', 'Frais'),
    ('event', 'Événement'),
    ('general', 'Général'),
    ('emergency', 'Urgence'),
)


class Announcement(models.Model):
    """Annonces"""
    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='announcements')
    priority = models.CharField(max_length=20, choices=MESSAGE_PRIORITY, default='normal')
    target_audience = models.JSONField(help_text="Types d'utilisateurs ciblés")
    publish_date = models.DateTimeField()
    expiry_date = models.DateTimeField(null=True, blank=True)
    is_published = models.BooleanField(default=False)
    attachments = models.FileField(upload_to='communications/announcements/', null=True, blank=True)

    class Meta:
        verbose_name = "Annonce"
        verbose_name_plural = "Annonces"
        ordering = ['-publish_date']

    def __str__(self):
        return self.title


class Message(models.Model):
    """Messagerie interne"""
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    subject = models.CharField(max_length=200)
    content = models.TextField()
    priority = models.CharField(max_length=20, choices=MESSAGE_PRIORITY, default='normal')
    is_read = models.BooleanField(default=False)
    sent_date = models.DateTimeField(auto_now_add=True)
    attachment = models.FileField(upload_to='communications/messages/', null=True, blank=True)
    message_type = models.CharField(max_length=50, default='general')

    class Meta:
        verbose_name = "Message"
        verbose_name_plural = "Messages"
        ordering = ['-sent_date']

    def __str__(self):
        return f"{self.subject} - {self.sender.username} → {self.receiver.username}"


class Notification(models.Model):
    """Notifications système"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_date = models.DateTimeField(auto_now_add=True)
    related_object_id = models.IntegerField(null=True, blank=True)
    related_object_type = models.CharField(max_length=50, blank=True)

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ['-created_date']

    def __str__(self):
        return f"{self.title} - {self.user.username}"
