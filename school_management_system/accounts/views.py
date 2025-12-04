from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from .models import UserProfile, Student, Teacher, Parent, Staff
from audit.utils import log_action, log_security_event


def register(request):
    """Vue d'inscription"""
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        user_type = request.POST.get('user_type')
        
        if password != password_confirm:
            messages.error(request, 'Les mots de passe ne correspondent pas.')
            return redirect('accounts:register')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Ce nom d\'utilisateur existe déjà.')
            return redirect('accounts:register')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Cet email est déjà utilisé.')
            return redirect('accounts:register')
        
        # Créer l'utilisateur
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )
        
        # Créer le profil
        UserProfile.objects.create(
            user=user,
            user_type=user_type,
            gender=request.POST.get('gender', 'M'),
            phone_number=request.POST.get('phone_number', ''),
            address=request.POST.get('address', ''),
            emergency_contact=request.POST.get('emergency_contact', '')
        )
        
        # Log registration
        log_security_event(
            user,
            'LOGIN',  # Registration counts as first login
            f'New user registered: {username} ({user_type})',
            request=request,
            success=True
        )
        
        messages.success(request, 'Inscription réussie ! Vous pouvez maintenant vous connecter.')
        return redirect('accounts:login')
    
    return render(request, 'accounts/register.html')


def user_login(request):
    """Vue de connexion"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            
            # Log successful login
            log_security_event(
                user,
                'LOGIN',
                f'User logged in successfully',
                request=request,
                success=True
            )
            
            messages.success(request, f'Bienvenue {user.get_full_name() or user.username} !')
            
            # Rediriger en fonction du type d'utilisateur
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('accounts:dashboard')
        else:
            # Log failed login attempt
            log_security_event(
                username,
                'LOGIN_FAILED',
                f'Failed login attempt for username: {username}',
                request=request,
                success=False
            )
            messages.error(request, 'Nom d\'utilisateur ou mot de passe incorrect.')
    
    return render(request, 'accounts/login.html')


@login_required
def user_logout(request):
    """Vue de déconnexion"""
    # Log before logout
    log_security_event(
        request.user,
        'LOGOUT',
        'User logged out',
        request=request,
        success=True
    )
    
    logout(request)
    messages.success(request, 'Vous avez été déconnecté avec succès.')
    return redirect('accounts:login')


@login_required
def dashboard(request):
    """Tableau de bord principal"""
    user_profile = request.user.profile
    context = {
        'user_profile': user_profile,
    }
    
    # Ajouter des données spécifiques selon le type d'utilisateur
    if user_profile.user_type == 'student':
        try:
            student = user_profile.student
            context['student'] = student
            context['recent_assessments'] = student.assessments.all()[:5]
            context['attendance_summary'] = student.attendances.filter(
                date__month=12
            ).count()
        except Student.DoesNotExist:
            pass
    
    elif user_profile.user_type == 'teacher':
        try:
            teacher = user_profile.teacher
            context['teacher'] = teacher
            context['classes'] = teacher.managed_classes.all()
            context['subjects'] = teacher.subjects.all()
        except Teacher.DoesNotExist:
            pass
    
    elif user_profile.user_type == 'parent':
        try:
            parent = user_profile.parent
            context['parent'] = parent
            context['children'] = [rel.student for rel in parent.student_relationships.all()]
        except Parent.DoesNotExist:
            pass
    
    return render(request, 'accounts/dashboard.html', context)


@login_required
def profile(request):
    """Vue du profil utilisateur"""
    user_profile = request.user.profile
    
    if request.method == 'POST':
        # Mise à jour du profil
        request.user.first_name = request.POST.get('first_name')
        request.user.last_name = request.POST.get('last_name')
        request.user.email = request.POST.get('email')
        request.user.save()
        
        user_profile.phone_number = request.POST.get('phone_number')
        user_profile.address = request.POST.get('address')
        user_profile.emergency_contact = request.POST.get('emergency_contact')
        
        if request.FILES.get('profile_picture'):
            user_profile.profile_picture = request.FILES['profile_picture']
        
        user_profile.save()
        
        # Log profile update
        log_action(
            request.user,
            'OTHER',
            f'Profile updated for {request.user.username}',
            request=request
        )
        
        messages.success(request, 'Profil mis à jour avec succès !')
        return redirect('accounts:profile')
    
    return render(request, 'accounts/profile.html', {'user_profile': user_profile})
