from django.db import models


ASSESSMENT_TYPES = (
    ('exam', 'Examen'),
    ('test', 'Test'),
    ('assignment', 'Devoir'),
    ('project', 'Projet'),
    ('quiz', 'Quiz'),
    ('practical', 'Pratique'),
)

TERMS = (
    ('1', 'Premier Trimestre'),
    ('2', 'Deuxième Trimestre'),
    ('3', 'Troisième Trimestre'),
)

GRADE_SCALE = (
    ('A+', 'A+ (95-100)'),
    ('A', 'A (90-94)'),
    ('A-', 'A- (85-89)'),
    ('B+', 'B+ (80-84)'),
    ('B', 'B (75-79)'),
    ('B-', 'B- (70-74)'),
    ('C+', 'C+ (65-69)'),
    ('C', 'C (60-64)'),
    ('D', 'D (50-59)'),
    ('F', 'F (Moins de 50)'),
)


class Assessment(models.Model):
    """Évaluations et notes"""
    student = models.ForeignKey('accounts.Student', on_delete=models.CASCADE, related_name='assessments')
    subject = models.ForeignKey('academic.Subject', on_delete=models.CASCADE)
    assessment_type = models.CharField(max_length=20, choices=ASSESSMENT_TYPES)
    term = models.CharField(max_length=1, choices=TERMS)
    academic_year = models.CharField(max_length=20, default='2024-2025')
    marks_obtained = models.DecimalField(max_digits=6, decimal_places=2)
    maximum_marks = models.DecimalField(max_digits=6, decimal_places=2)
    grade = models.CharField(max_length=2, choices=GRADE_SCALE, blank=True)
    remarks = models.TextField(blank=True)
    date_conducted = models.DateField()
    recorded_by = models.ForeignKey('accounts.Teacher', on_delete=models.SET_NULL, null=True)

    class Meta:
        verbose_name = "Évaluation"
        verbose_name_plural = "Évaluations"
        ordering = ['-date_conducted']

    def __str__(self):
        return f"{self.student.get_full_name()} - {self.subject.subject_name} - {self.get_assessment_type_display()}"

    def save(self, *args, **kwargs):
        # Calculer automatiquement le grade
        if self.marks_obtained and self.maximum_marks:
            percentage = (self.marks_obtained / self.maximum_marks) * 100
            self.grade = self.calculate_grade(percentage)
        super().save(*args, **kwargs)

    @staticmethod
    def calculate_grade(percentage):
        """Calculer le grade basé sur le pourcentage"""
        if percentage >= 95:
            return 'A+'
        elif percentage >= 90:
            return 'A'
        elif percentage >= 85:
            return 'A-'
        elif percentage >= 80:
            return 'B+'
        elif percentage >= 75:
            return 'B'
        elif percentage >= 70:
            return 'B-'
        elif percentage >= 65:
            return 'C+'
        elif percentage >= 60:
            return 'C'
        elif percentage >= 50:
            return 'D'
        else:
            return 'F'


class ReportCard(models.Model):
    """Bulletins scolaires"""
    student = models.ForeignKey('accounts.Student', on_delete=models.CASCADE, related_name='report_cards')
    term = models.CharField(max_length=1, choices=TERMS)
    academic_year = models.CharField(max_length=20, default='2024-2025')
    total_marks = models.DecimalField(max_digits=8, decimal_places=2)
    percentage = models.DecimalField(max_digits=5, decimal_places=2)
    overall_grade = models.CharField(max_length=2, choices=GRADE_SCALE)
    class_position = models.IntegerField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    generated_by = models.ForeignKey('accounts.Teacher', on_delete=models.SET_NULL, null=True)
    generated_date = models.DateTimeField(auto_now_add=True)
    is_published = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Bulletin"
        verbose_name_plural = "Bulletins"
        ordering = ['-generated_date']
        unique_together = ['student', 'term', 'academic_year']

    def __str__(self):
        return f"Bulletin - {self.student.get_full_name()} - Trimestre {self.term}"


class GradeConfiguration(models.Model):
    """Configuration des échelles de notation"""
    grade = models.CharField(max_length=2, choices=GRADE_SCALE, unique=True)
    min_marks = models.IntegerField()
    max_marks = models.IntegerField()
    grade_points = models.DecimalField(max_digits=3, decimal_places=2)

    class Meta:
        verbose_name = "Configuration de Grade"
        verbose_name_plural = "Configurations de Grades"
        ordering = ['-min_marks']

    def __str__(self):
        return f"{self.grade} ({self.min_marks}-{self.max_marks})"
