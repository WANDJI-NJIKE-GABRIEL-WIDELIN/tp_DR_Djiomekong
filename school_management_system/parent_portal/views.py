from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from accounts.models import Student, ParentStudentRelationship
from attendance.models import StudentAttendance
from assessment.models import Assessment, ReportCard
from timetable.models import Timetable
from examination.models import ExamSchedule, HallTicket

@login_required
def dashboard(request):
    """Tableau de bord principal pour les parents"""
    user_profile = request.user.profile
    if user_profile.user_type != 'parent':
        messages.error(request, "Accès réservé aux parents.")
        return redirect('home')
        
    try:
        parent_profile = request.user.profile.parent
        relationships = ParentStudentRelationship.objects.filter(parent=parent_profile)
        children = [rel.student for rel in relationships]
        
        # Si un seul enfant, rediriger directement vers son tableau de bord
        if len(children) == 1:
            return redirect('parent_portal:child_dashboard', student_id=children[0].id)
            
        context = {
            'children': children,
        }
        return render(request, 'parent_portal/dashboard.html', context)
        
    except Exception as e:
        messages.error(request, f"Erreur lors du chargement du profil parent: {str(e)}")
        return redirect('home')


@login_required
def child_dashboard(request, student_id):
    """Tableau de bord détaillé pour un enfant spécifique"""
    user_profile = request.user.profile
    if user_profile.user_type != 'parent':
        messages.error(request, "Accès réservé aux parents.")
        return redirect('home')
        
    try:
        parent_profile = request.user.profile.parent
        # Vérifier que l'enfant appartient bien à ce parent
        relationship = get_object_or_404(ParentStudentRelationship, parent=parent_profile, student_id=student_id)
        student = relationship.student
        
        # Récupérer les données clés
        # 1. Présence récente
        recent_attendance = StudentAttendance.objects.filter(student=student).order_by('-date')[:5]
        
        # 2. Dernières notes
        recent_grades = Assessment.objects.filter(student=student).order_by('-date_conducted')[:5]
        
        # 3. Prochains examens
        upcoming_exams = ExamSchedule.objects.filter(
            exam__start_date__gte=timezone.now().date()
        ).order_by('date')[:5] # Simplifié, idéalement filtrer par classe de l'élève
        
        context = {
            'student': student,
            'recent_attendance': recent_attendance,
            'recent_grades': recent_grades,
            'upcoming_exams': upcoming_exams,
        }
        return render(request, 'parent_portal/child_dashboard.html', context)
        
    except Exception as e:
        messages.error(request, f"Erreur: {str(e)}")
        return redirect('parent_portal:dashboard')


@login_required
def child_attendance(request, student_id):
    """Vue détaillée de la présence"""
    # Vérification parent (à factoriser idéalement)
    try:
        parent_profile = request.user.profile.parent
        relationship = get_object_or_404(ParentStudentRelationship, parent=parent_profile, student_id=student_id)
        student = relationship.student
        
        attendance_records = StudentAttendance.objects.filter(student=student).order_by('-date')
        
        # Stats simples
        total_days = attendance_records.count()
        present_days = attendance_records.filter(status='present').count()
        attendance_percentage = (present_days / total_days * 100) if total_days > 0 else 0
        
        context = {
            'student': student,
            'attendance_records': attendance_records,
            'attendance_percentage': round(attendance_percentage, 1),
        }
        return render(request, 'parent_portal/child_attendance.html', context)
        
    except Exception as e:
        return redirect('parent_portal:dashboard')


@login_required
def child_results(request, student_id):
    """Vue détaillée des résultats"""
    try:
        parent_profile = request.user.profile.parent
        relationship = get_object_or_404(ParentStudentRelationship, parent=parent_profile, student_id=student_id)
        student = relationship.student
        
        grades = Assessment.objects.filter(student=student).order_by('-date_conducted')
        report_cards = ReportCard.objects.filter(student=student, is_published=True).order_by('-generated_date')
        
        context = {
            'student': student,
            'grades': grades,
            'report_cards': report_cards,
        }
        return render(request, 'parent_portal/child_results.html', context)
        
    except Exception as e:
        return redirect('parent_portal:dashboard')


@login_required
def child_timetable(request, student_id):
    """Emploi du temps de l'enfant"""
    try:
        parent_profile = request.user.profile.parent
        relationship = get_object_or_404(ParentStudentRelationship, parent=parent_profile, student_id=student_id)
        student = relationship.student
        
        if student.current_class:
            timetable_entries = Timetable.objects.filter(class_id=student.current_class).order_by('day', 'start_time')
            
            # Organiser par jour
            days = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi']
            timetable_by_day = {day: [] for day in days}
            
            for entry in timetable_entries:
                if entry.day in timetable_by_day:
                    timetable_by_day[entry.day].append(entry)
        else:
            timetable_by_day = {}
            
        context = {
            'student': student,
            'timetable_by_day': timetable_by_day,
            'days': days,
        }
        return render(request, 'parent_portal/child_timetable.html', context)
        
    except Exception as e:
        return redirect('parent_portal:dashboard')
