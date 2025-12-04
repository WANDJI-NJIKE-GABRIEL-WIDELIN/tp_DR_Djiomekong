from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
from accounts.models import Student


class FeeStructure(models.Model):
    """
    Comprehensive fee structure for different classes and academic years.
    Defines all fee components and payment options.
    """
    name = models.CharField(
        max_length=200,
        help_text="e.g., 'Primary Grade 1 - 2024-2025'"
    )
    class_level = models.ForeignKey(
        'academic.Class',
        on_delete=models.CASCADE,
        related_name='fee_structures'
    )
    academic_year = models.CharField(max_length=20, default='2024-2025')
    
    # Fee Components
    tuition_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Main tuition fee"
    )
    library_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00')
    )
    lab_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00')
    )
    sports_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00')
    )
    transport_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00')
    )
    other_fees = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Miscellaneous fees"
    )
    
    # Payment Options
    allows_installments = models.BooleanField(
        default=True,
        help_text="Can students pay in installments?"
    )
    max_installments = models.IntegerField(
        default=3,
        help_text="Maximum number of installments allowed"
    )
    
    # Metadata
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Fee Structure"
        verbose_name_plural = "Fee Structures"
        ordering = ['-academic_year', 'class_level']
        unique_together = ['class_level', 'academic_year']
    
    def __str__(self):
        return f"{self.name} - {self.academic_year}"
    
    @property
    def total_fee(self):
        """Calculate total fee amount"""
        return (
            self.tuition_fee +
            self.library_fee +
            self.lab_fee +
            self.sports_fee +
            self.transport_fee +
            self.other_fees
        )


class Concession(models.Model):
    """
    Scholarships and fee discounts for students.
    """
    CONCESSION_TYPES = [
        ('scholarship', 'Scholarship'),
        ('sibling', 'Sibling Discount'),
        ('merit', 'Merit Based'),
        ('need', 'Financial Need'),
        ('staff_child', 'Staff Child'),
        ('other', 'Other'),
    ]
    
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='concessions'
    )
    academic_year = models.CharField(max_length=20, default='2024-2025')
    concession_type = models.CharField(max_length=20, choices=CONCESSION_TYPES)
    
    # Amount
    percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Discount percentage (0-100)"
    )
    fixed_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Fixed discount amount"
    )
    
    # Details
    reason = models.TextField(help_text="Reason for concession")
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='approved_concessions'
    )
    approved_date = models.DateField(null=True, blank=True)
    
    # Status
    is_active = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = "Fee Concession"
        verbose_name_plural = "Fee Concessions"
        ordering = ['-approved_date']
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.get_concession_type_display()}"
    
    def calculate_discount(self, total_amount):
        """Calculate discount amount for given total"""
        if self.percentage:
            return (total_amount * self.percentage) / 100
        elif self.fixed_amount:
            return self.fixed_amount
        return Decimal('0.00')


class PaymentPlan(models.Model):
    """
    Installment payment plans for students.
    """
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='payment_plans'
    )
    fee_structure = models.ForeignKey(
        FeeStructure,
        on_delete=models.CASCADE
    )
    academic_year = models.CharField(max_length=20, default='2024-2025')
    
    # Amounts
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Total fee after concessions"
    )
    
    # Installments
    number_of_installments = models.IntegerField()
    amount_per_installment = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    
    # Tracking
    paid_installments = models.IntegerField(default=0)
    amount_paid = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00')
    )
    next_due_date = models.DateField()
    
    # Status
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Payment Plan"
        verbose_name_plural = "Payment Plans"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.academic_year} ({self.paid_installments}/{self.number_of_installments})"
    
    @property
    def balance(self):
        """Remaining amount to be paid"""
        return self.total_amount - self.amount_paid
    
    @property
    def is_overdue(self):
        """Check if payment is overdue"""
        return (
            not self.is_completed and
            self.next_due_date < timezone.now().date()
        )


class Payment(models.Model):
    """
    Individual payment transactions.
    """
    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('bank_transfer', 'Bank Transfer'),
        ('cheque', 'Cheque'),
        ('card', 'Credit/Debit Card'),
        ('online', 'Online Payment'),
        ('mobile_money', 'Mobile Money'),
    ]
    
    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    # References
    payment_plan = models.ForeignKey(
        PaymentPlan,
        on_delete=models.CASCADE,
        related_name='payments',
        null=True,
        blank=True
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='payments'
    )
    
    # Payment Details
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default='pending'
    )
    
    # Transaction Info
    transaction_id = models.CharField(
        max_length=100,
        unique=True,
        help_text="Unique transaction reference"
    )
    receipt_number = models.CharField(
        max_length=50,
        unique=True,
        blank=True
    )
    
    # Payment Gateway (for online payments)
    gateway_transaction_id = models.CharField(
        max_length=200,
        blank=True,
        help_text="Gateway (e.g., Stripe) transaction ID"
    )
    gateway_response = models.JSONField(
        null=True,
        blank=True,
        help_text="Full gateway response"
    )
    
    # Details
    description = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    
    # Timestamps
    payment_date = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Processing
    received_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='received_payments'
    )
    
    class Meta:
        verbose_name = "Payment"
        verbose_name_plural = "Payments"
        ordering = ['-payment_date']
        indexes = [
            models.Index(fields=['-payment_date']),
            models.Index(fields=['student', '-payment_date']),
            models.Index(fields=['payment_status']),
        ]
    
    def __str__(self):
        return f"{self.receipt_number} - {self.student.get_full_name()} - {self.amount}"
    
    def save(self, *args, **kwargs):
        # Generate receipt number if not exists
        if not self.receipt_number and self.payment_status == 'completed':
            self.receipt_number = self.generate_receipt_number()
        super().save(*args, **kwargs)
    
    def generate_receipt_number(self):
        """Generate unique receipt number"""
        from datetime import datetime
        year = datetime.now().year
        month = datetime.now().month
        # Format: RCP-YYYY-MM-XXXXX
        last_receipt = Payment.objects.filter(
            receipt_number__startswith=f'RCP-{year}-{month:02d}'
        ).order_by('-receipt_number').first()
        
        if last_receipt:
            last_num = int(last_receipt.receipt_number.split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f'RCP-{year}-{month:02d}-{new_num:05d}'


class PaymentReminder(models.Model):
    """
    Track payment reminders sent to students/parents.
    """
    payment_plan = models.ForeignKey(
        PaymentPlan,
        on_delete=models.CASCADE,
        related_name='reminders'
    )
    
    # Reminder Details
    reminder_type = models.CharField(
        max_length=20,
        choices=[
            ('due_soon', 'Due Soon'),
            ('overdue', 'Overdue'),
            ('final_notice', 'Final Notice'),
        ]
    )
    days_before_due = models.IntegerField(
        help_text="Days before/after due date"
    )
    
    # Status
    sent_at = models.DateTimeField(auto_now_add=True)
    sent_via = models.CharField(
        max_length=20,
        choices=[
            ('email', 'Email'),
            ('sms', 'SMS'),
            ('both', 'Both'),
        ]
    )
    
    # Response
    notification_status = models.CharField(
        max_length=20,
        choices=[
            ('sent', 'Sent'),
            ('failed', 'Failed'),
            ('bounced', 'Bounced'),
        ],
        default='sent'
    )
    
    class Meta:
        verbose_name = "Payment Reminder"
        verbose_name_plural = "Payment Reminders"
        ordering = ['-sent_at']
    
    def __str__(self):
        return f"{self.payment_plan.student.get_full_name()} - {self.get_reminder_type_display()}"
