from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from accounts.models import Staff, Teacher, UserProfile
from .models import LeaveApplication, SalarySlip, LEAVE_TYPES

def is_admin(user):
    return user.is_superuser or user.profile.user_type == 'admin'

def is_staff_or_teacher(user):
    return user.profile.user_type in ['staff', 'teacher', 'admin']

@login_required
@user_passes_test(is_admin)
def staff_list(request):
    """Liste du personnel (Enseignants et Staff)"""
    teachers = Teacher.objects.all()
    staff_members = Staff.objects.all()
    
    context = {
        'teachers': teachers,
        'staff_members': staff_members,
    }
    return render(request, 'staff_management/staff_list.html', context)


@login_required
@user_passes_test(is_staff_or_teacher)
def leave_list(request):
    """Tableau de bord des congés"""
    user_profile = request.user.profile
    
    # Mes demandes
    if user_profile.user_type == 'staff':
        my_leaves = LeaveApplication.objects.filter(staff=user_profile.staff).order_by('-applied_date')
    elif user_profile.user_type == 'teacher':
        # Assuming teachers are also linked to Staff model or similar logic needed
        # For simplicity, let's assume current LeaveApplication is linked to Staff model only
        # In a real app, we'd link to User or have a GenericForeignKey
        messages.warning(request, "Module de congé pour enseignants en cours de développement.")
        return redirect('home')
    else:
        my_leaves = []

    # Demandes en attente (pour admin)
    pending_leaves = []
    if is_admin(request.user):
        pending_leaves = LeaveApplication.objects.filter(status='pending').order_by('applied_date')
        
    context = {
        'my_leaves': my_leaves,
        'pending_leaves': pending_leaves,
        'is_admin': is_admin(request.user),
    }
    return render(request, 'staff_management/leave_list.html', context)


@login_required
@user_passes_test(is_staff_or_teacher)
def apply_leave(request):
    """Demander un congé"""
    if request.method == 'POST':
        try:
            staff_member = request.user.profile.staff
            
            leave = LeaveApplication(
                staff=staff_member,
                leave_type=request.POST.get('leave_type'),
                start_date=request.POST.get('start_date'),
                end_date=request.POST.get('end_date'),
                reason=request.POST.get('reason')
            )
            leave.calculate_duration()
            leave.save()
            
            messages.success(request, "Demande de congé soumise avec succès.")
            return redirect('staff_management:leave_list')
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            
    context = {
        'leave_types': LEAVE_TYPES,
    }
    return render(request, 'staff_management/leave_form.html', context)


@login_required
@user_passes_test(is_admin)
def approve_leave(request, leave_id):
    """Approuver/Rejeter un congé"""
    leave = get_object_or_404(LeaveApplication, id=leave_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            leave.status = 'approved'
            leave.approved_by = request.user
            leave.approval_date = timezone.now()
            messages.success(request, "Congé approuvé.")
        elif action == 'reject':
            leave.status = 'rejected'
            leave.approved_by = request.user
            leave.approval_date = timezone.now()
            messages.warning(request, "Congé rejeté.")
            
        leave.save()
        
    return redirect('staff_management:leave_list')


@login_required
@user_passes_test(is_admin)
def payroll_list(request):
    """Liste des fiches de paie"""
    slips = SalarySlip.objects.all().order_by('-year', '-month')
    return render(request, 'staff_management/payroll_list.html', {'slips': slips})


@login_required
@user_passes_test(is_admin)
def generate_payroll(request):
    """Générer la paie pour le mois en cours"""
    if request.method == 'POST':
        month = int(request.POST.get('month'))
        year = int(request.POST.get('year'))
        
        active_staff = Staff.objects.filter(is_active=True)
        count = 0
        
        for staff in active_staff:
            # Vérifier si déjà généré
            if not SalarySlip.objects.filter(staff=staff, month=month, year=year).exists():
                SalarySlip.objects.create(
                    staff=staff,
                    month=month,
                    year=year,
                    basic_salary=staff.salary,
                    allowances=0, # Logique complexe à implémenter
                    deductions=0
                )
                count += 1
                
        messages.success(request, f"{count} fiches de paie générées pour {month}/{year}.")
        return redirect('staff_management:payroll_list')
        
    return render(request, 'staff_management/generate_payroll.html')
