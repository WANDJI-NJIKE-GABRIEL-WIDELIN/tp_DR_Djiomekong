from django.db import models
from django.contrib.auth.models import User


EVENT_TYPES = (
    ('academic', 'Académique'),
    ('sports', 'Sportif'),
    ('cultural', 'Culturel'),
    ('holiday', 'Congé'),
    ('meeting', 'Réunion'),
    ('exam', 'Examen'),
    ('ceremony', 'Cérémonie'),
    ('workshop', 'Atelier'),
    ('competition', 'Compétition'),
)

EVENT_STATUS = (
    ('scheduled', 'Planifié'),
    ('ongoing', 'En Cours'),
    ('completed', 'Terminé'),
    ('cancelled', 'Annulé'),
    ('postponed', 'Reporté'),
)

PARTICIPATION_TYPES = (
    ('mandatory', 'Obligatoire'),
    ('optional', 'Optionnel'),
    ('invite_only', 'Sur Invitation'),
)


class Event(models.Model):
    """Événements scolaires"""
    event_title = models.CharField(max_length=200)
    event_type = models.CharField(max_length=30, choices=EVENT_TYPES)
    description = models.TextField()
    organizer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='organized_events')
    start_date = models.DateField()
    end_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    venue = models.CharField(max_length=200)
    event_status = models.CharField(max_length=20, choices=EVENT_STATUS, default='scheduled')
    max_participants = models.IntegerField(null=True, blank=True)
    target_audience = models.JSONField(help_text="Types d'utilisateurs ciblés")
    participation_type = models.CharField(max_length=20, choices=PARTICIPATION_TYPES, default='optional')
    budget = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    event_image = models.ImageField(upload_to='events/', null=True, blank=True)
    registration_deadline = models.DateTimeField(null=True, blank=True)
    is_public = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Événement"
        verbose_name_plural = "Événements"
        ordering = ['-start_date']

    def __str__(self):
        return f"{self.event_title} - {self.start_date}"


class EventParticipant(models.Model):
    """Participants aux événements"""
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='participants')
    participant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event_participations')
    registration_date = models.DateTimeField(auto_now_add=True)
    attendance_status = models.CharField(max_length=20, default='registered')
    feedback = models.TextField(blank=True)
    rating = models.IntegerField(null=True, blank=True, help_text="Note sur 5")

    class Meta:
        verbose_name = "Participant"
        verbose_name_plural = "Participants"
        unique_together = ['event', 'participant']

    def __str__(self):
        return f"{self.event.event_title} - {self.participant.username}"


class EventResource(models.Model):
    """Ressources pour les événements"""
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='resources')
    resource_name = models.CharField(max_length=200)
    resource_type = models.CharField(max_length=100)
    quantity_required = models.IntegerField()
    quantity_available = models.IntegerField()
    responsible_person = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        verbose_name = "Ressource"
        verbose_name_plural = "Ressources"

    def __str__(self):
        return f"{self.resource_name} - {self.event.event_title}"
