from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Sum, Count
from django.utils import timezone
from datetime import timedelta
import uuid

from .models import FeeStructure, Payment, PaymentPlan, Concession
from accounts.models import Student
from audit.utils import log_action


def is_admin_or_staff(user):
    """Check if user is admin or finance staff"""
    return user.is_superuser or (
        hasattr(user, 'profile') and 
        user.profile.user_type in ['admin', 'staff']
    )


@login_required
@user_passes_test(is_admin_or_staff)
def finance_dashboard(request):
    """Finance dashboard with key metrics"""
    
    # Calculate metrics
    total_payments_today = Payment.objects.filter(
        payment_date__date=timezone.now().date(),
        payment_status='completed'
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    total_payments_month = Payment.objects.filter(
        payment_date__month=timezone.now().month,
        payment_date__year=timezone.now().year,
        payment_status='completed'
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    pending_payments = PaymentPlan.objects.filter(
        is_completed=False
    ).count()
    
    overdue_payments = PaymentPlan.objects.filter(
        is_completed=False,
        next_due_date__lt=timezone.now().date()
    ).count()
    
    # Recent payments
    recent_payments = Payment.objects.filter(
        payment_status='completed'
    ).select_related(
        'student__user_profile__user'
    ).order_by('-payment_date')[:10]
    
    context = {
        'total_payments_today': total_payments_today,
        'total_payments_month': total_payments_month,
        'pending_payments': pending_payments,
        'overdue_payments': overdue_payments,
        'recent_payments': recent_payments,
    }
    
    return render(request, 'finance/dashboard.html', context)


@login_required
@user_passes_test(is_admin_or_staff)
def fee_structure_list(request):
    """List all fee structures"""
    
    fee_structures = FeeStructure.objects.filter(
        is_active=True
    ).select_related('class_level').order_by('-academic_year', 'class_level')
    
    context = {
        'fee_structures': fee_structures,
    }
    
    return render(request, 'finance/fee_structure_list.html', context)


@login_required
def student_fees(request, student_id):
    """View fees and payment history for a student"""
    
    student = get_object_or_404(Student, id=student_id)
    
    # Check permissions
    user_profile = request.user.profile
    if user_profile.user_type == 'student':
        if not hasattr(user_profile, 'student') or user_profile.student.id != student.id:
            messages.error(request, "Vous ne pouvez voir que vos propres frais.")
            return redirect('accounts:dashboard')
    elif user_profile.user_type == 'parent':
        # Check if this is their child
        if hasattr(user_profile, 'parent'):
            children_ids = [rel.student.id for rel in user_profile.parent.student_relationships.all()]
            if student.id not in children_ids:
                messages.error(request, "Vous ne pouvez voir que les frais de vos enfants.")
                return redirect('accounts:dashboard')
    
    # Get payment plan
    payment_plan = PaymentPlan.objects.filter(
        student=student,
        is_completed=False
    ).select_related('fee_structure').first()
    
    # Get payment history
    payments = Payment.objects.filter(
        student=student
    ).order_by('-payment_date')
    
    # Get concessions
    concessions = Concession.objects.filter(
        student=student,
        is_active=True
    )
    
    context = {
        'student': student,
        'payment_plan': payment_plan,
        'payments': payments,
        'concessions': concessions,
    }
    
    return render(request, 'finance/student_fees.html', context)


@login_required
@user_passes_test(is_admin_or_staff)
def payment_list(request):
    """List all payments with filters"""
    
    payments = Payment.objects.select_related(
        'student__user_profile__user',
        'received_by'
    ).order_by('-payment_date')
    
    # Filters
    status_filter = request.GET.get('status')
    method_filter = request.GET.get('method')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    if status_filter:
        payments = payments.filter(payment_status=status_filter)
    if method_filter:
        payments = payments.filter(payment_method=method_filter)
    if date_from:
        payments = payments.filter(payment_date__date__gte=date_from)
    if date_to:
        payments = payments.filter(payment_date__date__lte=date_to)
    
    context = {
        'payments': payments[:100],  # Limit to 100
        'status_filter': status_filter,
        'method_filter': method_filter,
        'payment_methods': Payment.PAYMENT_METHODS,
        'payment_statuses': Payment.PAYMENT_STATUS,
    }
    
    return render(request, 'finance/payment_list.html', context)


@login_required
@user_passes_test(is_admin_or_staff)
def record_payment(request):
    """Record a new payment"""
    
    if request.method == 'POST':
        student_id = request.POST.get('student')
        amount = request.POST.get('amount')
        payment_method = request.POST.get('payment_method')
        payment_plan_id = request.POST.get('payment_plan')
        
        try:
            student = Student.objects.get(id=student_id)
            
            # Create payment
            payment = Payment.objects.create(
                student=student,
                payment_plan_id=payment_plan_id if payment_plan_id else None,
                amount=amount,
                payment_method=payment_method,
                payment_status='completed',
                transaction_id=str(uuid.uuid4()),
                payment_date=timezone.now(),
                received_by=request.user,
                description=request.POST.get('description', '')
            )
            
            # Update payment plan if applicable
            if payment_plan_id:
                payment_plan = PaymentPlan.objects.get(id=payment_plan_id)
                payment_plan.amount_paid += Decimal(amount)
                payment_plan.paid_installments += 1
                
                if payment_plan.amount_paid >= payment_plan.total_amount:
                    payment_plan.is_completed = True
                else:
                    # Set next due date
                    payment_plan.next_due_date = timezone.now().date() + timedelta(days=30)
                
                payment_plan.save()
            
            # Log action
            log_action(
                request.user,
                'OTHER',
                f'Payment recorded: {payment.receipt_number} - {student.get_full_name()} - {amount}',
                request=request
            )
            
            messages.success(request, f'Paiement enregistré avec succès. Reçu: {payment.receipt_number}')
            return redirect('finance:payment_list')
            
        except Exception as e:
            messages.error(request, f'Erreur: {str(e)}')
    
    # GET request
    students = Student.objects.filter(
        user_profile__user__is_active=True
    ).select_related('user_profile__user')
    
    context = {
        'students': students,
        'payment_methods': Payment.PAYMENT_METHODS,
    }
    
    return render(request, 'finance/record_payment.html', context)


@login_required
@user_passes_test(is_admin_or_staff)
def payment_plan_list(request):
    """List all payment plans"""
    
    payment_plans = PaymentPlan.objects.select_related(
        'student__user_profile__user',
        'fee_structure'
    ).order_by('-created_at')
    
    # Filter
    status_filter = request.GET.get('status')
    if status_filter == 'active':
        payment_plans = payment_plans.filter(is_completed=False)
    elif status_filter == 'completed':
        payment_plans = payment_plans.filter(is_completed=True)
    elif status_filter == 'overdue':
        payment_plans = payment_plans.filter(
            is_completed=False,
            next_due_date__lt=timezone.now().date()
        )
    
    context = {
        'payment_plans': payment_plans[:100],
        'status_filter': status_filter,
    }
    
    return render(request, 'finance/payment_plan_list.html', context)


@login_required
@user_passes_test(is_admin_or_staff)
def create_payment_plan(request, student_id):
    """Create a payment plan for a student"""
    
    student = get_object_or_404(Student, id=student_id)
    
    if request.method == 'POST':
        fee_structure_id = request.POST.get('fee_structure')
        number_of_installments = int(request.POST.get('installments'))
        
        try:
            fee_structure = FeeStructure.objects.get(id=fee_structure_id)
            
            # Calculate total with concessions
            total_fee = fee_structure.total_fee
            concessions = Concession.objects.filter(student=student, is_active=True)
            
            total_discount = sum(c.calculate_discount(total_fee) for c in concessions)
            final_amount = total_fee - total_discount
            
            # Create payment plan
            payment_plan = PaymentPlan.objects.create(
                student=student,
                fee_structure=fee_structure,
                academic_year=fee_structure.academic_year,
                total_amount=final_amount,
                number_of_installments=number_of_installments,
                amount_per_installment=final_amount / number_of_installments,
                next_due_date=timezone.now().date() + timedelta(days=30)
            )
            
            messages.success(request, 'Plan de paiement créé avec succès.')
            return redirect('finance:student_fees', student_id=student.id)
            
        except Exception as e:
            messages.error(request, f'Erreur: {str(e)}')
    
    fee_structures = FeeStructure.objects.filter(is_active=True)
    
    context = {
        'student': student,
        'fee_structures': fee_structures,
    }
    
    return render(request, 'finance/create_payment_plan.html', context)


@login_required
def generate_receipt(request, payment_id):
    """Generate PDF receipt for a payment"""
    
    payment = get_object_or_404(Payment, id=payment_id)
    
    # TODO: Implement PDF generation with ReportLab
    # For now, render HTML receipt
    
    context = {
        'payment': payment,
    }
    
    return render(request, 'finance/receipt.html', context)
