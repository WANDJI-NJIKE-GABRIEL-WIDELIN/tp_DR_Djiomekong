from django.db import models
from accounts.models import Teacher


CLASS_LEVELS = (
    ('nursery', 'Maternelle'),
    ('primary', 'Primaire'),
    ('secondary', 'Secondaire'),
    ('high_school', 'Lycée'),
)

CLASS_SECTIONS = (
    ('A', 'Section A'),
    ('B', 'Section B'),
    ('C', 'Section C'),
    ('D', 'Section D'),
)

SUBJECT_TYPES = (
    ('core', 'Matière Principale'),
    ('elective', 'Matière Optionnelle'),
    ('extra', 'Extra-scolaire'),
)


class Class(models.Model):
    """Modèle pour les classes"""
    class_name = models.CharField(max_length=100, verbose_name="Nom de la classe")
    class_level = models.CharField(max_length=20, choices=CLASS_LEVELS, verbose_name="Niveau")
    class_teacher = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, related_name='managed_classes')
    class_capacity = models.IntegerField(verbose_name="Capacité")
    academic_year = models.CharField(max_length=20, default='2024-2025')
    section = models.CharField(max_length=10, choices=CLASS_SECTIONS)
    classroom_number = models.CharField(max_length=20)
    is_active = models.BooleanField(default=True)
    created_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Classe"
        verbose_name_plural = "Classes"
        ordering = ['class_name']
        unique_together = ['class_name', 'section', 'academic_year']

    def __str__(self):
        return f"{self.class_name} - Section {self.section}"

    def get_student_count(self):
        return self.students.filter(is_active=True).count()


class Subject(models.Model):
    """Modèle pour les matières"""
    subject_name = models.CharField(max_length=100, verbose_name="Nom de la matière")
    subject_code = models.CharField(max_length=20, unique=True, verbose_name="Code matière")
    subject_type = models.CharField(max_length=20, choices=SUBJECT_TYPES)
    credit_hours = models.IntegerField(help_text="Heures de crédit")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    teachers = models.ManyToManyField(Teacher, related_name='subjects')

    class Meta:
        verbose_name = "Matière"
        verbose_name_plural = "Matières"
        ordering = ['subject_name']

    def __str__(self):
        return f"{self.subject_code} - {self.subject_name}"


class Enrollment(models.Model):
    """Inscription des étudiants aux classes"""
    student = models.ForeignKey('accounts.Student', on_delete=models.CASCADE, related_name='enrollments')
    class_name = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='enrollments')
    academic_year = models.CharField(max_length=20, default='2024-2025')
    enrollment_date = models.DateField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Inscription"
        verbose_name_plural = "Inscriptions"
        unique_together = ['student', 'class_name', 'academic_year']

    def __str__(self):
        return f"{self.student.get_full_name()} - {self.class_name}"
