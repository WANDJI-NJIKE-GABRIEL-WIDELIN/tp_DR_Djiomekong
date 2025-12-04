from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Exam, ExamSchedule, HallTicket, ExamCenter, EXAM_TYPES, EXAM_STATUS
from academic.models import Class, Subject, Enrollment
from accounts.models import Student


@login_required
def exam_list(request):
    """Liste des examens"""
    user_profile = request.user.profile
    
    # Filtres
    status_filter = request.GET.get('status')
    
    exams = Exam.objects.all().order_by('-start_date')
    
    if status_filter:
        exams = exams.filter(exam_status=status_filter)
        
    # Séparer par statut pour l'affichage
    upcoming_exams = exams.filter(exam_status='scheduled')
    ongoing_exams = exams.filter(exam_status='ongoing')
    completed_exams = exams.filter(exam_status__in=['completed', 'cancelled'])
    
    context = {
        'upcoming_exams': upcoming_exams,
        'ongoing_exams': ongoing_exams,
        'completed_exams': completed_exams,
        'status_filter': status_filter,
        'exam_status_choices': EXAM_STATUS,
    }
    return render(request, 'examination/exam_list.html', context)


@login_required
def create_exam(request):
    """Créer un nouvel examen"""
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'teacher']:
        messages.error(request, "Permission refusée.")
        return redirect('examination:exam_list')
        
    if request.method == 'POST':
        try:
            exam = Exam.objects.create(
                exam_name=request.POST.get('exam_name'),
                exam_type=request.POST.get('exam_type'),
                academic_year=request.POST.get('academic_year'),
                term=request.POST.get('term'),
                start_date=request.POST.get('start_date'),
                end_date=request.POST.get('end_date'),
                total_marks=request.POST.get('total_marks'),
                passing_marks=request.POST.get('passing_marks'),
                instructions=request.POST.get('instructions'),
                conducted_by=request.user
            )
            messages.success(request, f"Examen '{exam.exam_name}' créé avec succès.")
            return redirect('examination:exam_schedule_list', exam_id=exam.id)
        except Exception as e:
            messages.error(request, f"Erreur lors de la création: {str(e)}")
            
    context = {
        'exam_types': EXAM_TYPES,
    }
    return render(request, 'examination/create_exam.html', context)


@login_required
def exam_schedule_list(request, exam_id):
    """Voir le planning d'un examen"""
    exam = get_object_or_404(Exam, id=exam_id)
    schedules = ExamSchedule.objects.filter(exam=exam).order_by('exam_date', 'start_time')
    
    context = {
        'exam': exam,
        'schedules': schedules,
    }
    return render(request, 'examination/exam_schedule_list.html', context)


@login_required
def create_exam_schedule(request, exam_id):
    """Ajouter une épreuve au planning"""
    exam = get_object_or_404(Exam, id=exam_id)
    user_profile = request.user.profile
    
    if user_profile.user_type not in ['admin', 'teacher']:
        messages.error(request, "Permission refusée.")
        return redirect('examination:exam_schedule_list', exam_id=exam.id)
        
    if request.method == 'POST':
        try:
            ExamSchedule.objects.create(
                exam=exam,
                class_name_id=request.POST.get('class'),
                subject_id=request.POST.get('subject'),
                exam_date=request.POST.get('exam_date'),
                start_time=request.POST.get('start_time'),
                end_time=request.POST.get('end_time'),
                duration=request.POST.get('duration'),
                maximum_marks=request.POST.get('maximum_marks'),
                minimum_marks=request.POST.get('minimum_marks'),
                question_paper_code=request.POST.get('question_paper_code')
            )
            messages.success(request, "Épreuve ajoutée au planning.")
            return redirect('examination:exam_schedule_list', exam_id=exam.id)
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            
    classes = Class.objects.filter(is_active=True)
    subjects = Subject.objects.filter(is_active=True)
    
    context = {
        'exam': exam,
        'classes': classes,
        'subjects': subjects,
    }
    return render(request, 'examination/exam_schedule_form.html', context)


@login_required
def generate_hall_tickets(request, exam_id):
    """Générer les tickets d'admission"""
    exam = get_object_or_404(Exam, id=exam_id)
    user_profile = request.user.profile
    
    if user_profile.user_type not in ['admin', 'teacher']:
        messages.error(request, "Permission refusée.")
        return redirect('examination:exam_schedule_list', exam_id=exam.id)
        
    # Trouver toutes les classes concernées par cet examen
    class_ids = ExamSchedule.objects.filter(exam=exam).values_list('class_name', flat=True).distinct()
    
    # Trouver tous les étudiants inscrits dans ces classes
    enrollments = Enrollment.objects.filter(
        student_class__id__in=class_ids,
        is_active=True
    ).select_related('student')
    
    generated_count = 0
    default_center = ExamCenter.objects.first() # Simplification: prendre le premier centre
    
    for enrollment in enrollments:
        # Créer le ticket s'il n'existe pas déjà
        ticket, created = HallTicket.objects.get_or_create(
            student=enrollment.student,
            exam=exam,
            defaults={
                'exam_center': default_center,
                'hall_number': 'Hall A', # Par défaut
                'seat_number': f"S-{enrollment.student.id}-{exam.id}", # Génération simple
                'is_issued': True
            }
        )
        if created:
            generated_count += 1
            
    messages.success(request, f"{generated_count} tickets générés avec succès.")
    return redirect('examination:exam_schedule_list', exam_id=exam.id)


@login_required
def view_hall_ticket(request, ticket_id):
    """Voir/Imprimer un ticket"""
    ticket = get_object_or_404(HallTicket, id=ticket_id)
    
    # Vérification permission
    user_profile = request.user.profile
    if user_profile.user_type == 'student':
        if hasattr(user_profile, 'student') and user_profile.student != ticket.student:
            messages.error(request, "Vous ne pouvez voir que votre propre ticket.")
            return redirect('home')
            
    # Récupérer le planning pour cet étudiant (sa classe)
    # Note: Un étudiant peut avoir des examens de sa classe
    student_class = ticket.student.enrollments.filter(is_active=True).first().student_class
    
    schedules = ExamSchedule.objects.filter(
        exam=ticket.exam,
        class_name=student_class
    ).order_by('exam_date', 'start_time')
    
    context = {
        'ticket': ticket,
        'schedules': schedules,
    }
    return render(request, 'examination/hall_ticket.html', context)


@login_required
def my_hall_tickets(request):
    """Mes tickets (pour étudiant)"""
    user_profile = request.user.profile
    if user_profile.user_type != 'student':
        return redirect('examination:exam_list')
        
    tickets = HallTicket.objects.filter(student=user_profile.student).order_by('-issue_date')
    
    context = {
        'tickets': tickets
    }
    return render(request, 'examination/student_hall_tickets.html', context)
