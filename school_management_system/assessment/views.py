from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Avg, Max, Min, Count, Sum, Q
from django.utils import timezone
from datetime import date
from decimal import Decimal
from .models import Assessment, ReportCard, ASSESSMENT_TYPES, TERMS, GradeConfiguration
from academic.models import Subject, Class, Enrollment
from accounts.models import Student, Teacher
from .permissions import is_teacher_authorized_for_subject, get_teacher_subjects, teacher_subject_required
from audit.utils import log_action, log_model_change, get_changes_dict


@login_required
def assessment_list(request):
    """Liste de toutes les évaluations"""
    # Get subjects based on user role
    user_subjects = get_teacher_subjects(request.user)
    
    assessments = Assessment.objects.select_related(
        'student', 'subject', 'recorded_by'
    ).order_by('-date_conducted')
    
    # Filter assessments by teacher's subjects (if not admin)
    if request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.user_type == 'admin'):
        # Admins see all assessments
        pass
    elif hasattr(request.user, 'profile') and request.user.profile.user_type == 'teacher':
        # Teachers see only their subjects
        assessments = assessments.filter(subject__in=user_subjects)
    
    # Filtres
    subject_filter = request.GET.get('subject')
    term_filter = request.GET.get('term')
    type_filter = request.GET.get('type')
    year_filter = request.GET.get('year')
    
    if subject_filter:
        assessments = assessments.filter(subject_id=subject_filter)
    if term_filter:
        assessments = assessments.filter(term=term_filter)
    if type_filter:
        assessments = assessments.filter(assessment_type=type_filter)
    if year_filter:
        assessments = assessments.filter(academic_year=year_filter)
    
    # Grouper par évaluation unique (même sujet, type, date, terme)
    unique_assessments = assessments.values(
        'subject__subject_name', 
        'subject_id',
        'assessment_type', 
        'term', 
        'date_conducted',
        'maximum_marks',
        'academic_year'
    ).annotate(
        student_count=Count('id'),
        avg_marks=Avg('marks_obtained')
    ).order_by('-date_conducted')
    
    # Check if user is a teacher (for template display)
    is_teacher = hasattr(request.user, 'profile') and request.user.profile.user_type == 'teacher' and not request.user.is_superuser
    
    context = {
        'unique_assessments': unique_assessments[:50],  # Limiter à 50
        'subjects': user_subjects,  # Only show user's authorized subjects
        'subject_filter': subject_filter,
        'term_filter': term_filter,
        'type_filter': type_filter,
        'year_filter': year_filter,
        'assessment_types': ASSESSMENT_TYPES,
        'terms': TERMS,
        'is_teacher': is_teacher,
    }
    return render(request, 'assessment/assessment_list.html', context)


@login_required
def create_assessment(request):
    """Créer une nouvelle évaluation"""
    user_profile = request.user.profile
    
    if user_profile.user_type not in ['teacher', 'admin']:
        messages.error(request, "Vous n'avez pas la permission de créer des évaluations.")
        return redirect('assessment:assessment_list')
    
    # Get subjects based on user role
    user_subjects = get_teacher_subjects(request.user)
    
    if request.method == 'POST':
        subject_id = request.POST.get('subject')
        assessment_type = request.POST.get('assessment_type')
        term = request.POST.get('term')
        maximum_marks = request.POST.get('maximum_marks')
        date_conducted = request.POST.get('date_conducted')
        academic_year = request.POST.get('academic_year', '2024-2025')
        
        if not all([subject_id, assessment_type, term, maximum_marks, date_conducted]):
            messages.error(request, 'Veuillez remplir tous les champs obligatoires.')
            return redirect('assessment:create_assessment')
        
        # Check if teacher is authorized for this subject
        if not is_teacher_authorized_for_subject(request.user, int(subject_id)):
            messages.error(
                request,
                "Vous n'êtes pas autorisé à créer des évaluations pour cette matière. "
                "Vous ne pouvez créer des évaluations que pour les matières qui vous sont assignées."
            )
            return redirect('assessment:create_assessment')
        
        try:
            subject = Subject.objects.get(id=subject_id)
            teacher = None
            if hasattr(user_profile, 'teacher'):
                teacher = user_profile.teacher
            
            # Compter les évaluations créées
            created_count = 0
            
            # Récupérer tous les étudiants qui suivent ce sujet via leurs classes
            # (simplification: on prend tous les étudiants actifs)
            students = Student.objects.filter(user_profile__user__is_active=True)
            
            for student in students:
                Assessment.objects.create(
                    student=student,
                    subject=subject,
                    assessment_type=assessment_type,
                    term=term,
                    academic_year=academic_year,
                    marks_obtained=0,  # À remplir plus tard
                    maximum_marks=Decimal(maximum_marks),
                    date_conducted=date_conducted,
                    recorded_by=teacher,
                )
                created_count += 1
            
            messages.success(request, f'Évaluation créée pour {created_count} étudiant(s).')
            return redirect('assessment:assessment_list')
        
        except Exception as e:
            messages.error(request, f'Erreur: {str(e)}')
            return redirect('assessment:create_assessment')
    
    # Check if user is a teacher (for template display)
    is_teacher = hasattr(request.user, 'profile') and request.user.profile.user_type == 'teacher' and not request.user.is_superuser
    
    context = {
        'subjects': user_subjects,  # Only show authorized subjects
        'assessment_types': ASSESSMENT_TYPES,
        'terms': TERMS,
        'is_teacher': is_teacher,
    }
    return render(request, 'assessment/create_assessment.html', context)


@login_required
def submit_grades(request):
    """Soumettre les notes en masse pour une évaluation"""
    user_profile = request.user.profile
    
    if user_profile.user_type not in ['teacher', 'admin']:
        messages.error(request, "Vous n'avez pas la permission de soumettre des notes.")
        return redirect('assessment:assessment_list')
    
    # Récupérer les paramètres de l'évaluation
    subject_id = request.GET.get('subject')
    assessment_type = request.GET.get('type')
    term = request.GET.get('term')
    date_conducted = request.GET.get('date')
    
    # Check authorization for the subject before processing
    if subject_id and not is_teacher_authorized_for_subject(request.user, int(subject_id)):
        messages.error(
            request,
            "Vous n'êtes pas autorisé à soumettre des notes pour cette matière. "
            "Vous ne pouvez soumettre des notes que pour les matières qui vous sont assignées."
        )
        return redirect('assessment:assessment_list')
    
    if request.method == 'POST':
        subject_id = request.POST.get('subject_id')
        assessment_type = request.POST.get('assessment_type')
        term = request.POST.get('term')
        date_conducted = request.POST.get('date_conducted')
        
        # Double-check authorization on POST (security)
        if not is_teacher_authorized_for_subject(request.user, int(subject_id)):
            messages.error(
                request,
                "Vous n'êtes pas autorisé à modifier les notes de cette matière."
            )
            return redirect('assessment:assessment_list')
        
        try:
            # Récupérer toutes les évaluations correspondantes
            assessments = Assessment.objects.filter(
                subject_id=subject_id,
                assessment_type=assessment_type,
                term=term,
                date_conducted=date_conducted
            )
            
            updated_count = 0
            for assessment in assessments:
                student_id = str(assessment.student.id)
                marks = request.POST.get(f'marks_{student_id}')
                remarks = request.POST.get(f'remarks_{student_id}', '')
                
                if marks:
                    assessment.marks_obtained = Decimal(marks)
                    assessment.remarks = remarks
                    assessment.save()  # Auto-calcule le grade via le model
                    updated_count += 1
            
            messages.success(request, f'Notes mises à jour pour {updated_count} étudiant(s).')
            return redirect('assessment:assessment_list')
        
        except Exception as e:
            messages.error(request, f'Erreur: {str(e)}')
    
    # GET request - afficher le formulaire
    if not all([subject_id, assessment_type, term, date_conducted]):
        messages.error(request, 'Paramètres manquants.')
        return redirect('assessment:assessment_list')
    
    try:
        subject = Subject.objects.get(id=subject_id)
        
        # Récupérer toutes les évaluations pour cette combinaison
        assessments = Assessment.objects.filter(
            subject=subject,
            assessment_type=assessment_type,
            term=term,
            date_conducted=date_conducted
        ).select_related('student__user_profile__user').order_by(
            'student__user_profile__user__last_name'
        )
        
        if not assessments.exists():
            messages.warning(request, 'Aucune évaluation trouvée.')
            return redirect('assessment:assessment_list')
        
        maximum_marks = assessments.first().maximum_marks
        
        # Get subject teachers for display
        subject_teachers = subject.teachers.all()
        
        context = {
            'subject': subject,
            'assessment_type': assessment_type,
            'assessment_type_display': dict(ASSESSMENT_TYPES).get(assessment_type),
            'term': term,
            'term_display': dict(TERMS).get(term),
            'date_conducted': date_conducted,
            'assessments': assessments,
            'maximum_marks': maximum_marks,
            'subject_teachers': subject_teachers,
        }
        return render(request, 'assessment/submit_grades.html', context)
    
    except Subject.DoesNotExist:
        messages.error(request, 'Subject not found.')
        return redirect('assessment:assessment_list')


@login_required
def student_grades(request, student_id):
    """Notes d'un étudiant"""
    student = get_object_or_404(Student, id=student_id)
    
    # Vérifier les permissions
    user_profile = request.user.profile
    if user_profile.user_type == 'student':
        if not hasattr(user_profile, 'student') or user_profile.student.id != student.id:
            messages.error(request, "Vous ne pouvez voir que vos propres notes.")
            return redirect('accounts:dashboard')
    elif user_profile.user_type == 'parent':
        if hasattr(user_profile, 'parent'):
            children_ids = [rel.student.id for rel in user_profile.parent.student_relationships.all()]
            if student.id not in children_ids:
                messages.error(request, "Vous ne pouvez voir que les notes de vos enfants.")
                return redirect('accounts:dashboard')
    
    # Filtrer par terme
    term_filter = request.GET.get('term')
    year_filter = request.GET.get('year', '2024-2025')
    
    assessments = student.assessments.filter(academic_year=year_filter)
    
    if term_filter:
        assessments = assessments.filter(term=term_filter)
    
    assessments = assessments.select_related('subject').order_by('subject', '-date_conducted')
    
    # Calculer les statistiques
    if assessments.exists():
        total_percentage = 0
        count = 0
        for assessment in assessments:
            if assessment.maximum_marks > 0:
                percentage = (assessment.marks_obtained / assessment.maximum_marks) * 100
                total_percentage += percentage
                count += 1
        
        avg_percentage = (total_percentage / count) if count > 0 else 0
    else:
        avg_percentage = 0
    
    # Grouper par matière
    grades_by_subject = {}
    for assessment in assessments:
        subject_name = assessment.subject.subject_name
        if subject_name not in grades_by_subject:
            grades_by_subject[subject_name] = []
        grades_by_subject[subject_name].append(assessment)
    
    context = {
        'student': student,
        'assessments': assessments,
        'grades_by_subject': grades_by_subject,
        'avg_percentage': round(avg_percentage, 1),
        'term_filter': term_filter,
        'year_filter': year_filter,
        'terms': TERMS,
    }
    return render(request, 'assessment/student_grades.html', context)


@login_required
def generate_report_card(request):
    """Générer un bulletin scolaire"""
    user_profile = request.user.profile
    
    if user_profile.user_type not in ['teacher', 'admin']:
        messages.error(request, "Vous n'avez pas la permission de générer des bulletins.")
        return redirect('assessment:report_card_list')
    
    if request.method == 'POST':
        student_id = request.POST.get('student')
        term = request.POST.get('term')
        academic_year = request.POST.get('academic_year', '2024-2025')
        remarks = request.POST.get('remarks', '')
        
        try:
            student = Student.objects.get(id=student_id)
            
            # Vérifier si le bulletin existe déjà
            existing = ReportCard.objects.filter(
                student=student,
                term=term,
                academic_year=academic_year
            ).first()
            
            if existing:
                messages.warning(request, 'Un bulletin existe déjà pour cette période.')
                return redirect('assessment:view_report_card', report_card_id=existing.id)
            
            # Récupérer toutes les évaluations de l'étudiant pour ce terme
            assessments = Assessment.objects.filter(
                student=student,
                term=term,
                academic_year=academic_year
            )
            
            if not assessments.exists():
                messages.error(request, 'Aucune évaluation trouvée pour cet étudiant.')
                return redirect('assessment:generate_report_card')
            
            # Calculer les totaux
            total_marks = sum([a.marks_obtained for a in assessments])
            total_maximum = sum([a.maximum_marks for a in assessments])
            percentage = (total_marks / total_maximum * 100) if total_maximum > 0 else 0
            overall_grade = Assessment.calculate_grade(percentage)
            
            # Calculer la position dans la classe (simplifié)
            # TODO: Améliorer pour comparer uniquement les étudiants de la même classe
            class_position = 1
            
            # Créer le bulletin
            teacher = None
            if hasattr(user_profile, 'teacher'):
                teacher = user_profile.teacher
            
            report_card = ReportCard.objects.create(
                student=student,
                term=term,
                academic_year=academic_year,
                total_marks=total_marks,
                percentage=percentage,
                overall_grade=overall_grade,
                class_position=class_position,
                remarks=remarks,
                generated_by=teacher,
                is_published=False
            )
            
            messages.success(request, 'Bulletin généré avec succès.')
            return redirect('assessment:view_report_card', report_card_id=report_card.id)
        
        except Exception as e:
            messages.error(request, f'Erreur: {str(e)}')
            return redirect('assessment:generate_report_card')
    
    students = Student.objects.filter(user_profile__user__is_active=True)
    
    context = {
        'students': students,
        'terms': TERMS,
    }
    return render(request, 'assessment/report_card_form.html', context)


@login_required
def report_card_list(request):
    """Liste des bulletins"""
    report_cards = ReportCard.objects.select_related(
        'student__user_profile__user', 'generated_by'
    ).order_by('-generated_date')
    
    # Filtres
    term_filter = request.GET.get('term')
    year_filter = request.GET.get('year')
    published_filter = request.GET.get('published')
    
    if term_filter:
        report_cards = report_cards.filter(term=term_filter)
    if year_filter:
        report_cards = report_cards.filter(academic_year=year_filter)
    if published_filter:
        is_published = published_filter == 'true'
        report_cards = report_cards.filter(is_published=is_published)
    
    context = {
        'report_cards': report_cards[:100],
        'term_filter': term_filter,
        'year_filter': year_filter,
        'published_filter': published_filter,
        'terms': TERMS,
    }
    return render(request, 'assessment/report_card_list.html', context)


@login_required
def view_report_card(request, report_card_id):
    """Voir un bulletin"""
    report_card = get_object_or_404(
        ReportCard.objects.select_related('student__user_profile__user', 'generated_by'),
        id=report_card_id
    )
    
    # Vérifier les permissions
    user_profile = request.user.profile
    if not report_card.is_published:
        if user_profile.user_type not in ['teacher', 'admin']:
            messages.error(request, "Ce bulletin n'est pas encore publié.")
            return redirect('accounts:dashboard')
    
    if user_profile.user_type == 'student':
        if not hasattr(user_profile, 'student') or user_profile.student.id != report_card.student.id:
            messages.error(request, "Vous ne pouvez voir que votre propre bulletin.")
            return redirect('accounts:dashboard')
    
    # Récupérer les évaluations du trimestre
    assessments = Assessment.objects.filter(
        student=report_card.student,
        term=report_card.term,
        academic_year=report_card.academic_year
    ).select_related('subject').order_by('subject__subject_name')
    
    # Grouper par matière
    grades_by_subject = {}
    for assessment in assessments:
        subject_name = assessment.subject.subject_name
        if subject_name not in grades_by_subject:
            grades_by_subject[subject_name] = {
                'assessments': [],
                'total_marks': 0,
                'total_maximum': 0,
            }
        grades_by_subject[subject_name]['assessments'].append(assessment)
        grades_by_subject[subject_name]['total_marks'] += assessment.marks_obtained
        grades_by_subject[subject_name]['total_maximum'] += assessment.maximum_marks
    
    # Calculer les pourcentages par matière
    for subject_data in grades_by_subject.values():
        if subject_data['total_maximum'] > 0:
            percentage = (subject_data['total_marks'] / subject_data['total_maximum']) * 100
            subject_data['percentage'] = round(percentage, 1)
            subject_data['grade'] = Assessment.calculate_grade(percentage)
        else:
            subject_data['percentage'] = 0
            subject_data['grade'] = 'F'
    
    context = {
        'report_card': report_card,
        'grades_by_subject': grades_by_subject,
        'assessments': assessments,
    }
    return render(request, 'assessment/view_report_card.html', context)


@login_required
def publish_report_card(request, report_card_id):
    """Publier un bulletin"""
    user_profile = request.user.profile
    
    if user_profile.user_type not in ['teacher', 'admin']:
        messages.error(request, "Vous n'avez pas la permission de publier des bulletins.")
        return redirect('assessment:report_card_list')
    
    report_card = get_object_or_404(ReportCard, id=report_card_id)
    report_card.is_published = True
    report_card.save()
    

@login_required
def assessment_analytics(request):
    """Analyses des évaluations"""
    user_profile = request.user.profile
    
    if user_profile.user_type not in ['teacher', 'admin']:
        messages.error(request, "Vous n'avez pas la permission de voir les analyses.")
        return redirect('assessment:assessment_list')
    
    # Statistiques globales
    total_assessments = Assessment.objects.count()
    total_grades = Assessment.objects.exclude(marks_obtained=0).count()
    
    # Moyenne globale
    avg_score = Assessment.objects.aggregate(avg=Avg('marks_obtained'))['avg'] or 0
    
    # Distribution des grades
    grade_distribution = Assessment.objects.values('grade').annotate(
        count=Count('id')
    ).order_by('grade')
    
    # Performance par matière
    subject_performance = Assessment.objects.values(
        'subject__subject_name'
    ).annotate(
        avg_marks=Avg('marks_obtained'),
        count=Count('id')
    ).order_by('-avg_marks')
    
    # Top étudiants (par moyenne)
    top_students = Assessment.objects.values(
        'student__user_profile__user__first_name',
        'student__user_profile__user__last_name'
    ).annotate(
        avg=Avg('marks_obtained')
    ).order_by('-avg')[:10]
    
    context = {
        'total_assessments': total_assessments,
        'total_grades': total_grades,
        'avg_score': avg_score,
        'grade_distribution': grade_distribution,
        'subject_performance': subject_performance,
        'top_students': top_students,
    }
    return render(request, 'assessment/assessment_analytics.html', context)
