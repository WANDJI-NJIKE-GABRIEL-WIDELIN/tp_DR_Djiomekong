from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q, Avg
from django.utils import timezone
from datetime import datetime, timedelta, date
from .models import StudentAttendance, TeacherAttendance, ATTENDANCE_STATUS
from academic.models import Class, Enrollment
from accounts.models import Student, Teacher


@login_required
def mark_attendance(request):
    """Marquer la présence des étudiants (en masse)"""
    user_profile = request.user.profile
    
    # Seuls les enseignants et admins peuvent marquer la présence
    if user_profile.user_type not in ['teacher', 'admin']:
        messages.error(request, "Vous n'avez pas la permission de marquer la présence.")
        return redirect('accounts:dashboard')
    
    if request.method == 'POST':
        class_id = request.POST.get('class_id')
        date_str = request.POST.get('date')
        session = request.POST.get('session')
        
        if not all([class_id, date_str, session]):
            messages.error(request, 'Veuillez remplir tous les champs obligatoires.')
            return redirect('attendance:mark_attendance')
        
        try:
            class_obj = Class.objects.get(id=class_id)
            attendance_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            
            # Vérifier que la date n'est pas dans le futur
            if attendance_date > date.today():
                messages.error(request, 'Impossible de marquer la présence pour une date future.')
                return redirect('attendance:mark_attendance')
            
            # Récupérer l'enseignant
            teacher = None
            if hasattr(user_profile, 'teacher'):
                teacher = user_profile.teacher
            
            # Récupérer les étudiants inscrits
            enrollments = class_obj.enrollments.filter(is_active=True).select_related('student')
            
            # Marquer la présence pour chaque étudiant
            marked_count = 0
            updated_count = 0
            
            for enrollment in enrollments:
                student_id = str(enrollment.student.id)
                status = request.POST.get(f'status_{student_id}', 'present')
                remarks = request.POST.get(f'remarks_{student_id}', '')
                
                # Vérifier si la présence existe déjà
                attendance, created = StudentAttendance.objects.update_or_create(
                    student=enrollment.student,
                    date=attendance_date,
                    session=session,
                    defaults={
                        'class_name': class_obj,
                        'status': status,
                        'remarks': remarks,
                        'recorded_by': teacher,
                    }
                )
                
                if created:
                    marked_count += 1
                else:
                    updated_count += 1
            
            if marked_count > 0:
                messages.success(request, f'Présence marquée pour {marked_count} étudiant(s).')
            if updated_count > 0:
                messages.info(request, f'Présence mise à jour pour {updated_count} étudiant(s).')
            
            return redirect('attendance:mark_attendance')
        
        except Exception as e:
            messages.error(request, f'Erreur: {str(e)}')
            return redirect('attendance:mark_attendance')
    
    # GET request
    classes = Class.objects.filter(is_active=True).select_related('class_teacher')
    
    # Si une classe est sélectionnée, récupérer les étudiants
    selected_class_id = request.GET.get('class_id')
    selected_date = request.GET.get('date', date.today().strftime('%Y-%m-%d'))
    selected_session = request.GET.get('session', 'morning')
    
    students_data = []
    selected_class = None
    existing_attendance = {}
    
    if selected_class_id:
        try:
            selected_class = Class.objects.get(id=selected_class_id)
            enrollments = selected_class.enrollments.filter(
                is_active=True
            ).select_related('student__user_profile__user')
            
            # Récupérer les présences existantes pour cette date/session
            attendance_date = datetime.strptime(selected_date, '%Y-%m-%d').date()
            existing = StudentAttendance.objects.filter(
                class_name=selected_class,
                date=attendance_date,
                session=selected_session
            ).values('student_id', 'status', 'remarks')
            
            existing_attendance = {att['student_id']: att for att in existing}
            
            for enrollment in enrollments:
                student = enrollment.student
                existing_data = existing_attendance.get(student.id, {})
                students_data.append({
                    'student': student,
                    'status': existing_data.get('status', 'present'),
                    'remarks': existing_data.get('remarks', ''),
                })
        except Class.DoesNotExist:
            pass
    
    context = {
        'classes': classes,
        'selected_class': selected_class,
        'selected_date': selected_date,
        'selected_session': selected_session,
        'students_data': students_data,
        'attendance_statuses': ATTENDANCE_STATUS,
        'has_existing': bool(existing_attendance),
    }
    return render(request, 'attendance/mark_attendance.html', context)


@login_required
def attendance_report(request):
    """Rapport de présence avec filtres"""
    attendances = StudentAttendance.objects.select_related(
        'student__user_profile__user',
        'class_name',
        'recorded_by'
    ).order_by('-date', 'student__user_profile__user__last_name')
    
    # Filtres
    class_filter = request.GET.get('class')
    student_filter = request.GET.get('student')
    status_filter = request.GET.get('status')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    if class_filter:
        attendances = attendances.filter(class_name_id=class_filter)
    if student_filter:
        attendances = attendances.filter(student_id=student_filter)
    if status_filter:
        attendances = attendances.filter(status=status_filter)
    if date_from:
        attendances = attendances.filter(date__gte=date_from)
    if date_to:
        attendances = attendances.filter(date__lte=date_to)
    
    # Statistiques
    total_records = attendances.count()
    present_count = attendances.filter(status='present').count()
    absent_count = attendances.filter(status='absent').count()
    late_count = attendances.filter(status='late').count()
    excused_count = attendances.filter(status='excused').count()
    
    present_percent = (present_count / total_records * 100) if total_records > 0 else 0
    absent_percent = (absent_count / total_records * 100) if total_records > 0 else 0
    
    # Pagination simple (limiter à 100 résultats)
    attendances = attendances[:100]
    
    classes = Class.objects.filter(is_active=True)
    students = Student.objects.filter(user_profile__user__is_active=True)
    
    context = {
        'attendances': attendances,
        'classes': classes,
        'students': students,
        'class_filter': class_filter,
        'student_filter': student_filter,
        'status_filter': status_filter,
        'date_from': date_from,
        'date_to': date_to,
        'total_records': total_records,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'excused_count': excused_count,
        'present_percent': round(present_percent, 1),
        'absent_percent': round(absent_percent, 1),
        'attendance_statuses': ATTENDANCE_STATUS,
    }
    return render(request, 'attendance/attendance_report.html', context)


@login_required
def student_attendance_detail(request, student_id):
    """Détails de présence d'un étudiant"""
    student = get_object_or_404(Student, id=student_id)
    
    # Vérifier les permissions
    user_profile = request.user.profile
    if user_profile.user_type == 'student':
        if not hasattr(user_profile, 'student') or user_profile.student.id != student.id:
            messages.error(request, "Vous ne pouvez voir que votre propre présence.")
            return redirect('accounts:dashboard')
    elif user_profile.user_type == 'parent':
        # Vérifier si c'est un enfant du parent
        if hasattr(user_profile, 'parent'):
            children_ids = [rel.student.id for rel in user_profile.parent.student_relationships.all()]
            if student.id not in children_ids:
                messages.error(request, "Vous ne pouvez voir que la présence de vos enfants.")
                return redirect('accounts:dashboard')
    
    # Récupérer la période (mois actuel par défaut)
    month = request.GET.get('month')
    year = request.GET.get('year')
    
    if month and year:
        try:
            current_date = date(int(year), int(month), 1)
        except:
            current_date = date.today()
    else:
        current_date = date.today()
    
    # Calculer le premier et dernier jour du mois
    first_day = current_date.replace(day=1)
    if current_date.month == 12:
        last_day = current_date.replace(day=31)
    else:
        last_day = (current_date.replace(month=current_date.month + 1, day=1) - timedelta(days=1))
    
    # Récupérer les présences du mois
    monthly_attendances = student.attendances.filter(
        date__gte=first_day,
        date__lte=last_day
    ).order_by('-date')
    
    # Calculer les statistiques du mois
    total_days = monthly_attendances.count()
    present_days = monthly_attendances.filter(status='present').count()
    absent_days = monthly_attendances.filter(status='absent').count()
    late_days = monthly_attendances.filter(status='late').count()
    excused_days = monthly_attendances.filter(status='excused').count()
    half_days = monthly_attendances.filter(status='half_day').count()
    
    # Calculer le pourcentage de présence
    if total_days > 0:
        attendance_percent = ((present_days + (half_days * 0.5)) / total_days) * 100
    else:
        attendance_percent = 0
    
    # Créer un dictionnaire des présences par date
    attendance_by_date = {att.date: att for att in monthly_attendances}
    
    # Toutes les présences (pour l'historique complet)
    all_attendances = student.attendances.all()[:50]  # Limiter à 50 dernières
    
    context = {
        'student': student,
        'current_month': current_date,
        'prev_month': (first_day - timedelta(days=1)).replace(day=1),
        'next_month': last_day + timedelta(days=1),
        'monthly_attendances': monthly_attendances,
        'attendance_by_date': attendance_by_date,
        'all_attendances': all_attendances,
        'total_days': total_days,
        'present_days': present_days,
        'absent_days': absent_days,
        'late_days': late_days,
        'excused_days': excused_days,
        'half_days': half_days,
        'attendance_percent': round(attendance_percent, 1),
    }
    return render(request, 'attendance/student_attendance.html', context)


@login_required
def class_attendance_summary(request, class_id):
    """Résumé de présence pour une classe"""
    class_obj = get_object_or_404(Class, id=class_id)
    
    # Période (30 derniers jours par défaut)
    days = int(request.GET.get('days', 30))
    start_date = date.today() - timedelta(days=days)
    
    # Récupérer tous les étudiants de la classe
    enrollments = class_obj.enrollments.filter(is_active=True).select_related('student__user_profile__user')
    
    # Calculer les statistiques pour chaque étudiant
    students_stats = []
    low_attendance_students = []
    
    for enrollment in enrollments:
        student = enrollment.student
        
        # Présences de l'étudiant
        attendances = student.attendances.filter(
            class_name=class_obj,
            date__gte=start_date
        )
        
        total = attendances.count()
        present = attendances.filter(status='present').count()
        absent = attendances.filter(status='absent').count()
        late = attendances.filter(status='late').count()
        half_day = attendances.filter(status='half_day').count()
        
        if total > 0:
            percent = ((present + (half_day * 0.5)) / total) * 100
        else:
            percent = 0
        
        student_data = {
            'student': student,
            'total': total,
            'present': present,
            'absent': absent,
            'late': late,
            'percent': round(percent, 1),
        }
        
        students_stats.append(student_data)
        
        # Alerte pour présence < 75%
        if percent < 75 and total > 5:
            low_attendance_students.append(student_data)
    
    # Trier par pourcentage de présence
    students_stats.sort(key=lambda x: x['percent'], reverse=True)
    
    # Statistiques globales de la classe
    all_attendances = StudentAttendance.objects.filter(
        class_name=class_obj,
        date__gte=start_date
    )
    
    total_records = all_attendances.count()
    if total_records > 0:
        overall_present = all_attendances.filter(status='present').count()
        overall_percent = (overall_present / total_records) * 100
    else:
        overall_percent = 0
    
    context = {
        'class': class_obj,
        'days': days,
        'start_date': start_date,
        'students_stats': students_stats,
        'low_attendance_students': low_attendance_students,
        'overall_percent': round(overall_percent, 1),
        'total_students': enrollments.count(),
    }
    return render(request, 'attendance/class_attendance_summary.html', context)


@login_required
def teacher_attendance(request):
    """Présence des enseignants - clock in/out"""
    user_profile = request.user.profile
    
    # Vérifier que l'utilisateur est un enseignant
    if not hasattr(user_profile, 'teacher'):
        messages.error(request, "Cette page est réservée aux enseignants.")
        return redirect('accounts:dashboard')
    
    teacher = user_profile.teacher
    today = date.today()
    
    # Récupérer la présence du jour
    today_attendance = TeacherAttendance.objects.filter(
        teacher=teacher,
        date=today
    ).first()
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'check_in':
            if today_attendance and today_attendance.check_in:
                messages.warning(request, 'Vous avez déjà pointé aujourd\'hui.')
            else:
                from datetime import datetime
                TeacherAttendance.objects.create(
                    teacher=teacher,
                    date=today,
                    check_in=datetime.now().time(),
                    status='present',
                    recorded_by=request.user
                )
                messages.success(request, 'Entrée enregistrée avec succès.')
        
        elif action == 'check_out':
            if not today_attendance:
                messages.error(request, 'Vous devez d\'abord pointer l\'entrée.')
            elif today_attendance.check_out:
                messages.warning(request, 'Vous avez déjà pointé la sortie.')
            else:
                from datetime import datetime
                today_attendance.check_out = datetime.now().time()
                today_attendance.calculate_working_hours()
                messages.success(request, 'Sortie enregistrée avec succès.')
        
        return redirect('attendance:teacher_attendance')
    
    # Récupérer l'historique du mois
    first_day = today.replace(day=1)
    monthly_attendance = TeacherAttendance.objects.filter(
        teacher=teacher,
        date__gte=first_day,
        date__lte=today
    ).order_by('-date')
    
    # Calculer les heures totales du mois
    total_hours = sum([att.working_hours or 0 for att in monthly_attendance])
    
    context = {
        'teacher': teacher,
        'today_attendance': today_attendance,
        'monthly_attendance': monthly_attendance,
        'total_hours': round(total_hours, 2),
        'today': today,
    }
    return render(request, 'attendance/teacher_attendance.html', context)
