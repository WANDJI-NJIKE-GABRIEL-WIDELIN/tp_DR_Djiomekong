from django.db import models
from django.contrib.auth.models import User


EXAM_TYPES = (
    ('weekly_test', 'Test Hebdomadaire'),
    ('unit_test', 'Test d\'Unité'),
    ('mid_term', 'Mi-parcours'),
    ('final', 'Examen Final'),
    ('practical', 'Pratique'),
    ('project', 'Projet'),
    ('oral', 'Oral'),
)

EXAM_STATUS = (
    ('scheduled', 'Planifié'),
    ('ongoing', 'En Cours'),
    ('completed', 'Terminé'),
    ('cancelled', 'Annulé'),
    ('postponed', 'Reporté'),
)

HALL_ALLOCATION_STATUS = (
    ('allocated', 'Alloué'),
    ('available', 'Disponible'),
    ('reserved', 'Réservé'),
    ('maintenance', 'En Maintenance'),
)


class Exam(models.Model):
    """Examens"""
    exam_name = models.CharField(max_length=200)
    exam_type = models.CharField(max_length=30, choices=EXAM_TYPES)
    academic_year = models.CharField(max_length=20, default='2024-2025')
    term = models.CharField(max_length=1, choices=[('1', 'Trimestre 1'), ('2', 'Trimestre 2'), ('3', 'Trimestre 3')])
    start_date = models.DateField()
    end_date = models.DateField()
    total_marks = models.IntegerField()
    passing_marks = models.IntegerField()
    exam_status = models.CharField(max_length=20, choices=EXAM_STATUS, default='scheduled')
    conducted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    instructions = models.TextField(blank=True)

    class Meta:
        verbose_name = "Examen"
        verbose_name_plural = "Examens"
        ordering = ['-start_date']

    def __str__(self):
        return f"{self.exam_name} - {self.academic_year}"


class ExamSchedule(models.Model):
    """Planning des examens"""
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='schedules')
    class_name = models.ForeignKey('academic.Class', on_delete=models.CASCADE)
    subject = models.ForeignKey('academic.Subject', on_delete=models.CASCADE)
    exam_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    duration = models.IntegerField(help_text="Durée en minutes")
    maximum_marks = models.IntegerField()
    minimum_marks = models.IntegerField()
    question_paper_code = models.CharField(max_length=50, blank=True)
    examiner = models.ForeignKey('accounts.Teacher', on_delete=models.SET_NULL, null=True)

    class Meta:
        verbose_name = "Planning Examen"
        verbose_name_plural = "Plannings Examens"
        ordering = ['exam_date', 'start_time']

    def __str__(self):
        return f"{self.exam.exam_name} - {self.subject.subject_name} - {self.exam_date}"


class ExamCenter(models.Model):
    """Centres d'examen"""
    center_name = models.CharField(max_length=200)
    address = models.TextField()
    capacity = models.IntegerField()
    center_incharge = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    contact_number = models.CharField(max_length=15)

    class Meta:
        verbose_name = "Centre d'Examen"
        verbose_name_plural = "Centres d'Examen"

    def __str__(self):
        return self.center_name


class HallTicket(models.Model):
    """Tickets d'admission aux examens"""
    student = models.ForeignKey('accounts.Student', on_delete=models.CASCADE, related_name='hall_tickets')
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='hall_tickets')
    exam_center = models.ForeignKey(ExamCenter, on_delete=models.SET_NULL, null=True)
    hall_number = models.CharField(max_length=20)
    seat_number = models.CharField(max_length=20)
    issue_date = models.DateField(auto_now_add=True)
    is_issued = models.BooleanField(default=False)
    qr_code = models.ImageField(upload_to='examination/qr_codes/', null=True, blank=True)

    class Meta:
        verbose_name = "Ticket d'Admission"
        verbose_name_plural = "Tickets d'Admission"
        unique_together = ['student', 'exam']

    def __str__(self):
        return f"{self.student.get_full_name()} - {self.exam.exam_name}"


class HallAllocation(models.Model):
    """Allocation des salles"""
    exam_center = models.ForeignKey(ExamCenter, on_delete=models.CASCADE, related_name='allocations')
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='hall_allocations')
    student = models.ForeignKey('accounts.Student', on_delete=models.CASCADE)
    hall_number = models.CharField(max_length=20)
    seat_number = models.CharField(max_length=20)
    allocation_status = models.CharField(max_length=20, choices=HALL_ALLOCATION_STATUS, default='allocated')

    class Meta:
        verbose_name = "Allocation de Salle"
        verbose_name_plural = "Allocations de Salles"

    def __str__(self):
        return f"{self.hall_number} - Siège {self.seat_number}"


class InvigilatorAllocation(models.Model):
    """Affectation des surveillants"""
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='invigilators')
    teacher = models.ForeignKey('accounts.Teacher', on_delete=models.CASCADE, related_name='invigilation_duties')
    exam_center = models.ForeignKey(ExamCenter, on_delete=models.CASCADE)
    hall_number = models.CharField(max_length=20)
    duty_date = models.DateField()
    duty_time = models.TimeField()
    responsibilities = models.TextField(blank=True)

    class Meta:
        verbose_name = "Affectation Surveillant"
        verbose_name_plural = "Affectations Surveillants"

    def __str__(self):
        return f"{self.teacher.get_full_name()} - {self.exam.exam_name}"
