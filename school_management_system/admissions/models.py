from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import FileExtensionValidator


class AdmissionSession(models.Model):
    """
    Academic year admission period.
    Multiple sessions can exist (e.g., Fall 2024, Spring 2025).
    """
    name = models.CharField(
        max_length=200,
        help_text="e.g., 'Admissions 2024-2025'"
    )
    academic_year = models.CharField(max_length=20, default='2024-2025')
    
    # Dates
    start_date = models.DateField(
        help_text="When applications open"
    )
    end_date = models.DateField(
        help_text="Application deadline"
    )
    
    # Status
    is_active = models.BooleanField(
        default=True,
        help_text="Is this session currently accepting applications?"
    )
    
    # Limits
    max_applications = models.IntegerField(
        null=True,
        blank=True,
        help_text="Maximum number of applications (optional)"
    )
    application_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Application fee amount"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Admission Session"
        verbose_name_plural = "Admission Sessions"
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.name} ({self.academic_year})"
    
    @property
    def is_open(self):
        """Check if session is currently accepting applications"""
        today = timezone.now().date()
        return (
            self.is_active and
            self.start_date <= today <= self.end_date
        )
    
    @property
    def applications_count(self):
        """Count of submitted applications"""
        return self.applications.count()


class Application(models.Model):
    """
    Student admission application.
    """
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('under_review', 'Under Review'),
        ('interview_scheduled', 'Interview Scheduled'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('waitlist', 'Waitlist'),
        ('enrolled', 'Enrolled'),
    ]
    
    # Session
    session = models.ForeignKey(
        AdmissionSession,
        on_delete=models.CASCADE,
        related_name='applications'
    )
    
    # Reference number (auto-generated)
    application_number = models.CharField(
        max_length=50,
        unique=True,
        editable=False
    )
    
    # Student Information
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    date_of_birth = models.DateField()
    gender = models.CharField(
        max_length=1,
        choices=[('M', 'Male'), ('F', 'Female')]
    )
    nationality = models.CharField(max_length=100, default='Cameroon')
    
    # Contact Information
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    
    # Parent/Guardian Information
    parent_name = models.CharField(max_length=200)
    parent_relationship = models.CharField(
        max_length=50,
        choices=[
            ('father', 'Father'),
            ('mother', 'Mother'),
            ('guardian', 'Legal Guardian'),
        ]
    )
    parent_email = models.EmailField()
    parent_phone = models.CharField(max_length=20)
    parent_occupation = models.CharField(max_length=100, blank=True)
    
    # Application Details
    class_applied = models.ForeignKey(
        'academic.Class',
        on_delete=models.CASCADE
    )
    previous_school = models.CharField(
        max_length=200,
        blank=True,
        help_text="Previous school attended"
    )
    previous_class = models.CharField(
        max_length=100,
        blank=True,
        help_text="Last class/grade completed"
    )
    
    # Additional Information
    has_special_needs = models.BooleanField(default=False)
    special_needs_description = models.TextField(blank=True)
    medical_conditions = models.TextField(blank=True)
    
    # Status & Processing
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )
    submission_date = models.DateTimeField(null=True, blank=True)
    
    # Review
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_applications'
    )
    review_date = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    
    # Interview
    interview_date = models.DateTimeField(null=True, blank=True)
    interview_notes = models.TextField(blank=True)
    
    # Decision
    decision_date = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Application"
        verbose_name_plural = "Applications"
        ordering = ['-submission_date']
        indexes = [
            models.Index(fields=['application_number']),
            models.Index(fields=['status']),
            models.Index(fields=['-submission_date']),
        ]
    
    def __str__(self):
        return f"{self.application_number} - {self.get_full_name()}"
    
    def save(self, *args, **kwargs):
        # Generate application number if new
        if not self.application_number:
            self.application_number = self.generate_application_number()
        super().save(*args, **kwargs)
    
    def generate_application_number(self):
        """Generate unique application number"""
        from datetime import datetime
        year = datetime.now().year
        
        # Format: APP-YYYY-XXXXX
        last_app = Application.objects.filter(
            application_number__startswith=f'APP-{year}'
        ).order_by('-application_number').first()
        
        if last_app:
            last_num = int(last_app.application_number.split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f'APP-{year}-{new_num:05d}'
    
    def get_full_name(self):
        """Get applicant's full name"""
        if self.middle_name:
            return f"{self.first_name} {self.middle_name} {self.last_name}"
        return f"{self.first_name} {self.last_name}"
    
    def submit(self):
        """Mark application as submitted"""
        if self.status == 'draft':
            self.status = 'submitted'
            self.submission_date = timezone.now()
            self.save()


class ApplicationDocument(models.Model):
    """
    Documents uploaded with application.
    """
    DOCUMENT_TYPES = [
        ('birth_cert', 'Birth Certificate'),
        ('photo', 'Passport Photo'),
        ('transcript', 'Previous School Transcript'),
        ('report_card', 'Report Card'),
        ('id_card', 'ID Card'),
        ('medical', 'Medical Certificate'),
        ('recommendation', 'Recommendation Letter'),
        ('other', 'Other'),
    ]
    
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name='documents'
    )
    document_type = models.CharField(
        max_length=20,
        choices=DOCUMENT_TYPES
    )
    
    # File upload
    file = models.FileField(
        upload_to='applications/%Y/%m/',
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx']
            )
        ]
    )
    
    # Metadata
    file_name = models.CharField(max_length=255)
    file_size = models.IntegerField(help_text="File size in bytes")
    description = models.CharField(max_length=200, blank=True)
    
    # Verification
    is_verified = models.BooleanField(
        default=False,
        help_text="Document verified by admin"
    )
    verified_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    verification_date = models.DateTimeField(null=True, blank=True)
    
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Application Document"
        verbose_name_plural = "Application Documents"
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.get_document_type_display()} - {self.application.application_number}"
    
    def save(self, *args, **kwargs):
        if self.file:
            self.file_name = self.file.name
            self.file_size = self.file.size
        super().save(*args, **kwargs)


class ApplicationComment(models.Model):
    """
    Internal comments/notes on applications.
    """
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    comment = models.TextField()
    
    # Visibility
    is_internal = models.BooleanField(
        default=True,
        help_text="Internal note (not visible to applicant)"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Application Comment"
        verbose_name_plural = "Application Comments"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Comment by {self.user.username} on {self.application.application_number}"
