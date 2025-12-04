from django.db import models
from django.contrib.auth.models import User


OBSERVATION_TYPES = (
    ('academic', 'Académique'),
    ('behavior', 'Comportement'),
    ('health', 'Santé'),
    ('other', 'Autre'),
)


class ParentObservation(models.Model):
    """Observations des parents"""
    parent = models.ForeignKey('accounts.Parent', on_delete=models.CASCADE, related_name='observations')
    student = models.ForeignKey('accounts.Student', on_delete=models.CASCADE, related_name='parent_observations')
    observation_date = models.DateField(auto_now_add=True)
    observation_type = models.CharField(max_length=20, choices=OBSERVATION_TYPES)
    description = models.TextField()
    suggestions = models.TextField(blank=True)
    is_acknowledged = models.BooleanField(default=False)
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    acknowledgement_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Observation Parent"
        verbose_name_plural = "Observations Parents"
        ordering = ['-observation_date']

    def __str__(self):
        return f"{self.parent.user_profile.user.get_full_name()} - {self.student.get_full_name()}"


class FeeReminder(models.Model):
    """Rappels de frais"""
    parent = models.ForeignKey('accounts.Parent', on_delete=models.CASCADE, related_name='fee_reminders')
    student = models.ForeignKey('accounts.Student', on_delete=models.CASCADE, related_name='fee_reminders')
    fee_type = models.CharField(max_length=100)
    due_date = models.DateField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reminder_sent_date = models.DateTimeField(auto_now_add=True)
    reminder_type = models.CharField(max_length=50, default='email')
    is_paid = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Rappel de Frais"
        verbose_name_plural = "Rappels de Frais"
        ordering = ['-due_date']

    def __str__(self):
        return f"{self.student.get_full_name()} - {self.fee_type} - {self.amount}€"


class ParentAccessLog(models.Model):
    """Logs d'accès des parents"""
    parent = models.ForeignKey('accounts.Parent', on_delete=models.CASCADE, related_name='access_logs')
    login_time = models.DateTimeField(auto_now_add=True)
    logout_time = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField()
    activity = models.TextField(blank=True)

    class Meta:
        verbose_name = "Log d'Accès Parent"
        verbose_name_plural = "Logs d'Accès Parents"
        ordering = ['-login_time']

    def __str__(self):
        return f"{self.parent.user_profile.user.get_full_name()} - {self.login_time}"
