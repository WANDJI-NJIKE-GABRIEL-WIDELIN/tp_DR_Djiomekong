from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q
from .models import Class, Subject, Enrollment
from accounts.models import Student, Teacher


@login_required
def class_list(request):
    """Liste de toutes les classes"""
    classes = Class.objects.filter(is_active=True).annotate(
        student_count=Count('enrollments', filter=Q(enrollments__is_active=True))
    ).select_related('class_teacher')
    
    # Filtres
    level_filter = request.GET.get('level')
    year_filter = request.GET.get('year')
    
    if level_filter:
        classes = classes.filter(class_level=level_filter)
    if year_filter:
        classes = classes.filter(academic_year=year_filter)
    
    context = {
        'classes': classes,
        'level_filter': level_filter,
        'year_filter': year_filter,
        'class_levels': dict(Class._meta.get_field('class_level').choices),
    }
    return render(request, 'academic/class_list.html', context)


@login_required
def class_detail(request, class_id):
    """Détails d'une classe"""
    class_obj = get_object_or_404(
        Class.objects.select_related('class_teacher'),
        id=class_id
    )
    
    # Récupérer les étudiants inscrits
    enrollments = class_obj.enrollments.filter(
        is_active=True
    ).select_related('student__user_profile__user')
    
    # Récupérer l'emploi du temps
    timetable_entries = class_obj.timetable_entries.filter(
        is_active=True
    ).select_related('subject', 'teacher').order_by('day', 'period_number')
    
    context = {
        'class': class_obj,
        'enrollments': enrollments,
        'timetable_entries': timetable_entries,
        'student_count': enrollments.count(),
    }
    return render(request, 'academic/class_detail.html', context)


@login_required
def class_create(request):
    """Créer une nouvelle classe"""
    # Vérifier les permissions
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'teacher']:
        messages.error(request, "Vous n'avez pas la permission de créer des classes.")
        return redirect('academic:class_list')
    
    if request.method == 'POST':
        class_name = request.POST.get('class_name')
        class_level = request.POST.get('class_level')
        section = request.POST.get('section')
        class_teacher_id = request.POST.get('class_teacher')
        class_capacity = request.POST.get('class_capacity')
        classroom_number = request.POST.get('classroom_number')
        academic_year = request.POST.get('academic_year', '2024-2025')
        
        # Validation
        if not all([class_name, class_level, section, class_capacity, classroom_number]):
            messages.error(request, 'Veuillez remplir tous les champs obligatoires.')
            return redirect('academic:class_create')
        
        try:
            class_teacher = Teacher.objects.get(id=class_teacher_id) if class_teacher_id else None
            
            # Créer la classe
            new_class = Class.objects.create(
                class_name=class_name,
                class_level=class_level,
                section=section,
                class_teacher=class_teacher,
                class_capacity=int(class_capacity),
                classroom_number=classroom_number,
                academic_year=academic_year,
            )
            
            messages.success(request, f'La classe {new_class} a été créée avec succès.')
            return redirect('academic:class_detail', class_id=new_class.id)
        
        except Exception as e:
            messages.error(request, f'Erreur lors de la création de la classe: {str(e)}')
            return redirect('academic:class_create')
    
    # GET request
    teachers = Teacher.objects.filter(user_profile__user__is_active=True)
    context = {
        'teachers': teachers,
        'class_levels': Class._meta.get_field('class_level').choices,
        'class_sections': Class._meta.get_field('section').choices,
    }
    return render(request, 'academic/class_form.html', context)


@login_required
def class_update(request, class_id):
    """Modifier une classe existante"""
    class_obj = get_object_or_404(Class, id=class_id)
    
    # Vérifier les permissions
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'teacher']:
        messages.error(request, "Vous n'avez pas la permission de modifier des classes.")
        return redirect('academic:class_detail', class_id=class_id)
    
    if request.method == 'POST':
        class_obj.class_name = request.POST.get('class_name')
        class_obj.class_level = request.POST.get('class_level')
        class_obj.section = request.POST.get('section')
        class_obj.class_capacity = int(request.POST.get('class_capacity'))
        class_obj.classroom_number = request.POST.get('classroom_number')
        class_obj.academic_year = request.POST.get('academic_year')
        
        class_teacher_id = request.POST.get('class_teacher')
        if class_teacher_id:
            class_obj.class_teacher = Teacher.objects.get(id=class_teacher_id)
        
        try:
            class_obj.save()
            messages.success(request, f'La classe {class_obj} a été mise à jour.')
            return redirect('academic:class_detail', class_id=class_id)
        except Exception as e:
            messages.error(request, f'Erreur: {str(e)}')
    
    teachers = Teacher.objects.filter(user_profile__user__is_active=True)
    context = {
        'class': class_obj,
        'teachers': teachers,
        'class_levels': Class._meta.get_field('class_level').choices,
        'class_sections': Class._meta.get_field('section').choices,
        'is_update': True,
    }
    return render(request, 'academic/class_form.html', context)


@login_required
def subject_list(request):
    """Liste de toutes les matières"""
    subjects = Subject.objects.filter(is_active=True).prefetch_related('teachers')
    
    # Filtres
    type_filter = request.GET.get('type')
    if type_filter:
        subjects = subjects.filter(subject_type=type_filter)
    
    context = {
        'subjects': subjects,
        'type_filter': type_filter,
        'subject_types': dict(Subject._meta.get_field('subject_type').choices),
    }
    return render(request, 'academic/subject_list.html', context)


@login_required
def subject_detail(request, subject_id):
    """Détails d'une matière"""
    subject = get_object_or_404(
        Subject.objects.prefetch_related('teachers__user_profile__user'),
        id=subject_id
    )
    
    context = {
        'subject': subject,
    }
    return render(request, 'academic/subject_detail.html', context)


@login_required
def subject_create(request):
    """Créer une nouvelle matière"""
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'teacher']:
        messages.error(request, "Vous n'avez pas la permission de créer des matières.")
        return redirect('academic:subject_list')
    
    if request.method == 'POST':
        subject_name = request.POST.get('subject_name')
        subject_code = request.POST.get('subject_code')
        subject_type = request.POST.get('subject_type')
        credit_hours = request.POST.get('credit_hours')
        description = request.POST.get('description', '')
        teacher_ids = request.POST.getlist('teachers')
        
        if not all([subject_name, subject_code, subject_type, credit_hours]):
            messages.error(request, 'Veuillez remplir tous les champs obligatoires.')
            return redirect('academic:subject_create')
        
        try:
            # Créer la matière
            subject = Subject.objects.create(
                subject_name=subject_name,
                subject_code=subject_code,
                subject_type=subject_type,
                credit_hours=int(credit_hours),
                description=description,
            )
            
            # Ajouter les enseignants
            if teacher_ids:
                teachers = Teacher.objects.filter(id__in=teacher_ids)
                subject.teachers.set(teachers)
            
            messages.success(request, f'La matière {subject} a été créée avec succès.')
            return redirect('academic:subject_detail', subject_id=subject.id)
        
        except Exception as e:
            messages.error(request, f'Erreur: {str(e)}')
            return redirect('academic:subject_create')
    
    teachers = Teacher.objects.filter(user_profile__user__is_active=True)
    context = {
        'teachers': teachers,
        'subject_types': Subject._meta.get_field('subject_type').choices,
    }
    return render(request, 'academic/subject_form.html', context)


@login_required
def subject_update(request, subject_id):
    """Modifier une matière existante"""
    subject = get_object_or_404(Subject, id=subject_id)
    
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'teacher']:
        messages.error(request, "Vous n'avez pas la permission de modifier des matières.")
        return redirect('academic:subject_detail', subject_id=subject_id)
    
    if request.method == 'POST':
        subject.subject_name = request.POST.get('subject_name')
        subject.subject_code = request.POST.get('subject_code')
        subject.subject_type = request.POST.get('subject_type')
        subject.credit_hours = int(request.POST.get('credit_hours'))
        subject.description = request.POST.get('description', '')
        
        teacher_ids = request.POST.getlist('teachers')
        
        try:
            subject.save()
            
            if teacher_ids:
                teachers = Teacher.objects.filter(id__in=teacher_ids)
                subject.teachers.set(teachers)
            
            messages.success(request, f'La matière {subject} a été mise à jour.')
            return redirect('academic:subject_detail', subject_id=subject_id)
        except Exception as e:
            messages.error(request, f'Erreur: {str(e)}')
    
    teachers = Teacher.objects.filter(user_profile__user__is_active=True)
    context = {
        'subject': subject,
        'teachers': teachers,
        'subject_types': Subject._meta.get_field('subject_type').choices,
        'is_update': True,
    }
    return render(request, 'academic/subject_form.html', context)


@login_required
def enrollment_list(request):
    """Liste de toutes les inscriptions"""
    enrollments = Enrollment.objects.select_related(
        'student__user_profile__user',
        'class_name__class_teacher'
    )
    
    # Filtres
    class_filter = request.GET.get('class')
    year_filter = request.GET.get('year')
    active_filter = request.GET.get('active')
    
    if class_filter:
        enrollments = enrollments.filter(class_name_id=class_filter)
    if year_filter:
        enrollments = enrollments.filter(academic_year=year_filter)
    if active_filter:
        enrollments = enrollments.filter(is_active=active_filter == 'true')
    
    classes = Class.objects.filter(is_active=True)
    
    context = {
        'enrollments': enrollments,
        'classes': classes,
        'class_filter': class_filter,
        'year_filter': year_filter,
        'active_filter': active_filter,
    }
    return render(request, 'academic/enrollment_list.html', context)


@login_required
def enrollment_create(request):
    """Inscrire un étudiant à une classe"""
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'teacher']:
        messages.error(request, "Vous n'avez pas la permission d'inscrire des étudiants.")
        return redirect('academic:enrollment_list')
    
    if request.method == 'POST':
        student_id = request.POST.get('student')
        class_id = request.POST.get('class_name')
        academic_year = request.POST.get('academic_year', '2024-2025')
        
        if not all([student_id, class_id]):
            messages.error(request, 'Veuillez sélectionner un étudiant et une classe.')
            return redirect('academic:enrollment_create')
        
        try:
            student = Student.objects.get(id=student_id)
            class_obj = Class.objects.get(id=class_id)
            
            # Vérifier la capacité
            current_count = class_obj.enrollments.filter(is_active=True).count()
            if current_count >= class_obj.class_capacity:
                messages.error(request, f'La classe {class_obj} a atteint sa capacité maximale.')
                return redirect('academic:enrollment_create')
            
            # Vérifier si l'inscription existe déjà
            if Enrollment.objects.filter(
                student=student,
                class_name=class_obj,
                academic_year=academic_year,
                is_active=True
            ).exists():
                messages.warning(request, 'Cet étudiant est déjà inscrit dans cette classe.')
                return redirect('academic:enrollment_create')
            
            # Créer l'inscription
            enrollment = Enrollment.objects.create(
                student=student,
                class_name=class_obj,
                academic_year=academic_year,
            )
            
            messages.success(request, f'{student.get_full_name()} a été inscrit dans {class_obj}.')
            return redirect('academic:class_detail', class_id=class_obj.id)
        
        except Exception as e:
            messages.error(request, f'Erreur: {str(e)}')
            return redirect('academic:enrollment_create')
    
    students = Student.objects.filter(user_profile__user__is_active=True)
    classes = Class.objects.filter(is_active=True)
    
    context = {
        'students': students,
        'classes': classes,
    }
    return render(request, 'academic/enrollment_form.html', context)


@login_required
def student_classes(request, student_id):
    """Classes d'un étudiant spécifique"""
    student = get_object_or_404(Student, id=student_id)
    
    # Vérifier les permissions
    user_profile = request.user.profile
    if user_profile.user_type == 'student':
        # Les étudiants ne peuvent voir que leurs propres classes
        if not hasattr(user_profile, 'student') or user_profile.student.id != student.id:
            messages.error(request, "Vous n'avez pas la permission de voir ces informations.")
            return redirect('accounts:dashboard')
    
    enrollments = student.enrollments.filter(
        is_active=True
    ).select_related('class_name__class_teacher')
    
    context = {
        'student': student,
        'enrollments': enrollments,
    }
    return render(request, 'academic/student_classes.html', context)
