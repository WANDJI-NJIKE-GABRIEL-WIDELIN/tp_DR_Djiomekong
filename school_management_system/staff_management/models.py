from django.db import models
from django.contrib.auth.models import User


LEAVE_TYPES = (
    ('sick', 'Congé Maladie'),
    ('casual', 'Congé Occasionnel'),
    ('earned', 'Congé Acquis'),
    ('maternity', 'Congé Maternité'),
    ('paternity', 'Congé Paternité'),
    ('emergency', 'Congé d\'Urgence'),
    ('vacation', 'Congé de Vacances'),
)

LEAVE_STATUS = (
    ('pending', 'En Attente'),
    ('approved', 'Approuvé'),
    ('rejected', 'Rejeté'),
    ('cancelled', 'Annulé'),
)


class LeaveApplication(models.Model):
    """Demandes de congé"""
    staff = models.ForeignKey('accounts.Staff', on_delete=models.CASCADE, related_name='leave_applications')
    leave_type = models.CharField(max_length=20, choices=LEAVE_TYPES)
    start_date = models.DateField()
    end_date = models.DateField()
    duration = models.IntegerField(help_text="Nombre de jours")
    reason = models.TextField()
    supporting_document = models.FileField(upload_to='staff/leave_documents/', null=True, blank=True)
    applied_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=LEAVE_STATUS, default='pending')
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_leaves')
    approval_date = models.DateTimeField(null=True, blank=True)
    comments = models.TextField(blank=True)

    class Meta:
        verbose_name = "Demande de Congé"
        verbose_name_plural = "Demandes de Congé"
        ordering = ['-applied_date']

    def __str__(self):
        return f"{self.staff.user_profile.user.get_full_name()} - {self.get_leave_type_display()}"

    def calculate_duration(self):
        """Calculer la durée du congé"""
        if self.start_date and self.end_date:
            self.duration = (self.end_date - self.start_date).days + 1
            self.save()


class SalarySlip(models.Model):
    """Fiches de paie"""
    staff = models.ForeignKey('accounts.Staff', on_delete=models.CASCADE, related_name='salary_slips')
    month = models.IntegerField()
    year = models.IntegerField()
    basic_salary = models.DecimalField(max_digits=10, decimal_places=2)
    allowances = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    net_salary = models.DecimalField(max_digits=10, decimal_places=2)
    generated_date = models.DateTimeField(auto_now_add=True)
    is_paid = models.BooleanField(default=False)
    payment_date = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "Fiche de Paie"
        verbose_name_plural = "Fiches de Paie"
        ordering = ['-year', '-month']
        unique_together = ['staff', 'month', 'year']

    def __str__(self):
        return f"{self.staff.user_profile.user.get_full_name()} - {self.month}/{self.year}"

    def save(self, *args, **kwargs):
        # Calculer automatiquement le salaire net
        self.net_salary = self.basic_salary + self.allowances - self.deductions
        super().save(*args, **kwargs)


class StaffDocument(models.Model):
    """Documents du personnel"""
    staff = models.ForeignKey('accounts.Staff', on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=100)
    document_file = models.FileField(upload_to='staff/documents/')
    upload_date = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name = "Document Personnel"
        verbose_name_plural = "Documents Personnel"
        ordering = ['-upload_date']

    def __str__(self):
        return f"{self.staff.user_profile.user.get_full_name()} - {self.document_type}"
