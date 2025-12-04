"""
Permission helpers for assessment module.
Ensures teachers can only access subjects they are assigned to.
"""
from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps
from academic.models import Subject
from accounts.models import Teacher


def is_teacher_authorized_for_subject(user, subject):
    """
    Check if user is authorized to access/modify a subject.
    
    Args:
        user: Django User object
        subject: Subject object or subject_id
        
    Returns:
        bool: True if user is authorized, False otherwise
    """
    # Admins and superusers have full access
    if user.is_superuser:
        return True
    
    if not hasattr(user, 'profile'):
        return False
    
    user_profile = user.profile
    
    if user_profile.user_type == 'admin':
        return True
    
    # Check if user is a teacher
    if user_profile.user_type != 'teacher':
        return False
    
    if not hasattr(user_profile, 'teacher'):
        return False
    
    teacher = user_profile.teacher
    
    # Get subject object if ID was passed
    if isinstance(subject, int):
        try:
            subject = Subject.objects.get(id=subject)
        except Subject.DoesNotExist:
            return False
    
    # Check if teacher is assigned to this subject
    return subject.teachers.filter(id=teacher.id).exists()


def get_teacher_subjects(user):
    """
    Get all subjects assigned to a teacher.
    
    Args:
        user: Django User object
        
    Returns:
        QuerySet: Subject queryset or all subjects if user is admin
    """
    # Admins and superusers see all subjects
    if user.is_superuser:
        return Subject.objects.filter(is_active=True)
    
    if not hasattr(user, 'profile'):
        return Subject.objects.none()
    
    user_profile = user.profile
    
    if user_profile.user_type == 'admin':
        return Subject.objects.filter(is_active=True)
    
    # Return empty queryset if not a teacher
    if user_profile.user_type != 'teacher':
        return Subject.objects.none()
    
    if not hasattr(user_profile, 'teacher'):
        return Subject.objects.none()
    
    teacher = user_profile.teacher
    
    # Return only subjects assigned to this teacher
    return teacher.subjects.filter(is_active=True)


def teacher_subject_required(view_func):
    """
    Decorator to ensure teacher can only access their assigned subjects.
    Expects 'subject_id' in request.GET or request.POST.
    
    Usage:
        @login_required
        @teacher_subject_required
        def my_view(request):
            ...
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        # Get subject_id from GET or POST
        subject_id = request.GET.get('subject') or request.POST.get('subject_id')
        
        if not subject_id:
            messages.error(request, "ID de matière manquant.")
            return redirect('assessment:assessment_list')
        
        # Check authorization
        if not is_teacher_authorized_for_subject(request.user, int(subject_id)):
            messages.error(
                request, 
                "Vous n'êtes pas autorisé à accéder à cette matière. "
                "Vous ne pouvez accéder qu'aux matières qui vous sont assignées."
            )
            return redirect('assessment:assessment_list')
        
        return view_func(request, *args, **kwargs)
    
    return wrapper


def get_user_role_display(user):
    """
    Get user's role display name.
    
    Args:
        user: Django User object
        
    Returns:
        str: Role display name
    """
    if user.is_superuser:
        return "Superutilisateur"
    
    if hasattr(user, 'profile'):
        return user.profile.get_user_type_display()
    
    return "Utilisateur"
