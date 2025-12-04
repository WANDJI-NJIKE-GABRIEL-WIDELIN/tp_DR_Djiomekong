from django.db import models


ATTENDANCE_STATUS = (
    ('present', 'Présent'),
    ('absent', 'Absent'),
    ('late', 'En retard'),
    ('excused', 'Excusé'),
    ('half_day', 'Demi-journée'),
)


class StudentAttendance(models.Model):
    """Présence des étudiants"""
    student = models.ForeignKey('accounts.Student', on_delete=models.CASCADE, related_name='attendances')
    class_name = models.ForeignKey('academic.Class', on_delete=models.CASCADE)
    subject = models.ForeignKey('academic.Subject', on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateField()
    status = models.CharField(max_length=20, choices=ATTENDANCE_STATUS)
    remarks = models.TextField(blank=True)
    recorded_by = models.ForeignKey('accounts.Teacher', on_delete=models.SET_NULL, null=True)
    session = models.CharField(max_length=20, choices=[('morning', 'Matin'), ('afternoon', 'Après-midi')])
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Présence Étudiant"
        verbose_name_plural = "Présences Étudiants"
        ordering = ['-date']
        unique_together = ['student', 'date', 'session']

    def __str__(self):
        return f"{self.student.get_full_name()} - {self.date} - {self.get_status_display()}"


class TeacherAttendance(models.Model):
    """Présence des enseignants"""
    teacher = models.ForeignKey('accounts.Teacher', on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField()
    check_in = models.TimeField()
    check_out = models.TimeField(null=True, blank=True)
    working_hours = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=ATTENDANCE_STATUS)
    remarks = models.TextField(blank=True)
    recorded_by = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True)

    class Meta:
        verbose_name = "Présence Enseignant"
        verbose_name_plural = "Présences Enseignants"
        ordering = ['-date']
        unique_together = ['teacher', 'date']

    def __str__(self):
        return f"{self.teacher.get_full_name()} - {self.date}"

    def calculate_working_hours(self):
        """Calculer les heures de travail"""
        if self.check_in and self.check_out:
            from datetime import datetime, timedelta
            check_in_dt = datetime.combine(self.date, self.check_in)
            check_out_dt = datetime.combine(self.date, self.check_out)
            delta = check_out_dt - check_in_dt
            self.working_hours = delta.total_seconds() / 3600
            self.save()


class StaffAttendance(models.Model):
    """Présence du personnel"""
    staff = models.ForeignKey('accounts.Staff', on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField()
    check_in = models.TimeField()
    check_out = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=ATTENDANCE_STATUS)
    remarks = models.TextField(blank=True)

    class Meta:
        verbose_name = "Présence Personnel"
        verbose_name_plural = "Présences Personnel"
        ordering = ['-date']
        unique_together = ['staff', 'date']

    def __str__(self):
        return f"{self.staff.user_profile.user.get_full_name()} - {self.date}"
