from django.db import models


DAY_CHOICES = (
    ('monday', 'Lundi'),
    ('tuesday', 'Mardi'),
    ('wednesday', 'Mercredi'),
    ('thursday', 'Jeudi'),
    ('friday', 'Vendredi'),
    ('saturday', 'Samedi'),
)

PERIOD_TYPES = (
    ('lecture', 'Cours'),
    ('practical', 'Pratique'),
    ('break', 'Pause'),
    ('activity', 'Activité'),
    ('lab', 'Laboratoire'),
)


class Timetable(models.Model):
    """Emploi du temps"""
    class_name = models.ForeignKey('academic.Class', on_delete=models.CASCADE, related_name='timetable_entries')
    day = models.CharField(max_length=20, choices=DAY_CHOICES)
    period_number = models.IntegerField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    subject = models.ForeignKey('academic.Subject', on_delete=models.SET_NULL, null=True, blank=True)
    teacher = models.ForeignKey('accounts.Teacher', on_delete=models.SET_NULL, null=True)
    period_type = models.CharField(max_length=20, choices=PERIOD_TYPES, default='lecture')
    room_number = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Emploi du temps"
        verbose_name_plural = "Emplois du temps"
        ordering = ['day', 'period_number']
        unique_together = ['class_name', 'day', 'period_number']

    def __str__(self):
        return f"{self.class_name} - {self.get_day_display()} - Période {self.period_number}"


class TimetableConfig(models.Model):
    """Configuration de l'emploi du temps"""
    school_start_time = models.TimeField(default='08:00')
    school_end_time = models.TimeField(default='16:00')
    period_duration = models.IntegerField(help_text="Durée en minutes", default=45)
    break_duration = models.IntegerField(help_text="Durée en minutes", default=15)

    class Meta:
        verbose_name = "Configuration Emploi du temps"
        verbose_name_plural = "Configurations Emplois du temps"

    def __str__(self):
        return f"Configuration {self.school_start_time} - {self.school_end_time}"
