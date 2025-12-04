from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Count, Avg, Sum, Q, F
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.http import HttpResponse
from datetime import timedelta
import json
import csv

from accounts.models import Student, Teacher
from attendance.models import StudentAttendance
from assessment.models import Assessment
from academic.models import Class
# from finance.models import Transaction # Assuming finance app exists or will exist

def is_admin(user):
    return user.is_superuser or user.profile.user_type == 'admin'

@login_required
@user_passes_test(is_admin)
def analytics_dashboard(request):
    """Tableau de bord principal analytique avec insights BI"""
    
    # === 1. KPIs Principaux ===
    total_students = Student.objects.filter(is_active=True).count()
    total_teachers = Teacher.objects.count()
    
    # Taux de présence
    today = timezone.now().date()
    thirty_days_ago = today - timedelta(days=30)
    
    attendance_recent = StudentAttendance.objects.filter(date__gte=thirty_days_ago)
    total_attendance = attendance_recent.count()
    present_count = attendance_recent.filter(status='present').count()
    attendance_rate = (present_count / total_attendance * 100) if total_attendance > 0 else 0
    
    # Taux d'occupation des classes
    classes = Class.objects.filter(is_active=True)
    total_capacity = sum([c.class_capacity for c in classes])
    occupation_rate = (total_students / total_capacity * 100) if total_capacity > 0 else 0
    
    # === 2. Alertes & Recommandations ===
    alerts = []
    recommendations = []
    
    # Alerte présence faible
    if attendance_rate < 75:
        alerts.append({
            'type': 'danger',
            'icon': 'exclamation-triangle',
            'title': 'Alerte Critique : Taux de présence très faible',
            'message': f'Le taux de présence est de {attendance_rate:.1f}% (seuil critique : 75%)',
            'action': 'Contacter immédiatement les parents des élèves absents'
        })
    elif attendance_rate < 85:
        alerts.append({
            'type': 'warning',
            'icon': 'exclamation-circle',
            'title': 'Attention : Taux de présence en baisse',
            'message': f'Le taux de présence est de {attendance_rate:.1f}% (objectif : 85%+)',
            'action': 'Renforcer le suivi des absences'
        })
    
    # Alerte occupation
    if occupation_rate > 95:
        alerts.append({
            'type': 'warning',
            'icon': 'users',
            'title': 'Surcharge : Classes saturées',
            'message': f'Taux d\'occupation : {occupation_rate:.1f}%',
            'action': 'Envisager d\'ouvrir de nouvelles sections'
        })
    elif occupation_rate < 60:
        recommendations.append({
            'priority': 'medium',
            'category': 'Optimisation',
            'suggestion': 'Classes sous-utilisées',
            'detail': f'Occupation à {occupation_rate:.1f}%. Envisager fusion de classes pour optimiser ressources.'
        })
    
    # Tendance effectifs (comparaison avec mois précédent)
    last_month = today - timedelta(days=60)
    students_last_month = Student.objects.filter(
        admission_date__lte=last_month,
        admission_date__gte=last_month - timedelta(days=30)
    ).count()
    students_this_month = Student.objects.filter(admission_date__gte=thirty_days_ago).count()
    
    student_growth = ((students_this_month - students_last_month) / students_last_month * 100) if students_last_month > 0 else 0
    
    if student_growth < -15:
        alerts.append({
            'type': 'danger',
            'icon': 'chart-line-down',
            'title': 'Baisse significative des effectifs',
            'message': f'Baisse de {abs(student_growth):.1f}% ce mois',
            'action': 'Analyser les causes et lancer campagne de recrutement'
        })
    
    # === 3. Graphiques ===
    
    # Distribution par classe
    students_by_class = Student.objects.filter(is_active=True).values('current_class__class_name').annotate(count=Count('id')).order_by('current_class__class_name')
    class_labels = [item['current_class__class_name'] for item in students_by_class if item['current_class__class_name']]
    class_data = [item['count'] for item in students_by_class if item['current_class__class_name']]
    
    # Tendance admissions (6 derniers mois)
    six_months_ago = today - timedelta(days=180)
    admissions = Student.objects.filter(admission_date__gte=six_months_ago) \
        .extra(select={'month': "strftime('%%Y-%%m', admission_date)"}) \
        .values('month') \
        .annotate(count=Count('id')) \
        .order_by('month')
        
    admission_labels = [item['month'] for item in admissions]
    admission_data = [item['count'] for item in admissions]
    
    # === 4. Performance académique résumé ===
    total_assessments = Assessment.objects.count()
    if total_assessments > 0:
        avg_performance = Assessment.objects.aggregate(avg=Avg('marks_obtained'))['avg'] or 0
        max_marks_avg = Assessment.objects.aggregate(avg=Avg('maximum_marks'))['avg'] or 100
        success_rate = (avg_performance / max_marks_avg * 100) if max_marks_avg > 0 else 0
        
        if success_rate < 50:
            alerts.append({
                'type': 'danger',
                'icon': 'chart-bar',
                'title': 'Performance académique critique',
                'message': f'Taux de réussite moyen : {success_rate:.1f}%',
                'action': 'Intervention pédagogique urgente requise'
            })
        elif success_rate < 65:
            recommendations.append({
                'priority': 'high',
                'category': 'Académique',
                'suggestion': 'Renforcer le soutien pédagogique',
                'detail': f'Taux de réussite à {success_rate:.1f}%. Mettre en place cours de soutien.'
            })
    else:
        success_rate = 0
    
    context = {
        # KPIs
        'total_students': total_students,
        'total_teachers': total_teachers,
        'attendance_rate': round(attendance_rate, 1),
        'occupation_rate': round(occupation_rate, 1),
        'success_rate': round(success_rate, 1),
        'student_growth': round(student_growth, 1),
        
        # Alertes et recommandations
        'alerts': alerts,
        'recommendations': recommendations,
        
        # Graphiques
        'class_labels': json.dumps(class_labels),
        'class_data': json.dumps(class_data),
        'admission_labels': json.dumps(admission_labels),
        'admission_data': json.dumps(admission_data),
    }
    return render(request, 'analytics/dashboard.html', context)


@login_required
@user_passes_test(is_admin)
def academic_performance(request):
    """Rapport de performance académique avec insights BI"""
    
    # Moyenne par matière
    subject_performance = Assessment.objects.values('subject__subject_name').annotate(
        avg_score=Avg('marks_obtained'),
        avg_total=Avg('maximum_marks'),
        count=Count('id')
    ).order_by('-avg_score')
    
    subject_labels = []
    subject_data = []
    subject_rates = []
    
    # Calcul des taux de réussite par matière
    for item in subject_performance:
        if item['subject__subject_name']:
            subject_labels.append(item['subject__subject_name'])
            subject_data.append(float(item['avg_score']))
            rate = (item['avg_score'] / item['avg_total'] * 100) if item['avg_total'] > 0 else 0
            subject_rates.append(rate)
    
    # === Analyse et recommandations ===
    insights = []
    recommendations = []
    
    # Top 3 meilleures matières
    if len(subject_rates) >= 3:
        top_subjects = [(subject_labels[i], subject_rates[i]) for i in range(min(3, len(subject_rates)))]
        insights.append({
            'type': 'success',
            'title': 'Matières Performantes',
            'items': [f"{subj}: {rate:.1f}%" for subj, rate in top_subjects]
        })
    
    # Matières problématiques (taux < 50%)
    weak_subjects = [(subject_labels[i], subject_rates[i]) for i in range(len(subject_rates)) if subject_rates[i] < 50]
    if weak_subjects:
        insights.append({
            'type': 'danger',
            'title': 'Matières Critiques (< 50%)',
            'items': [f"{subj}: {rate:.1f}%" for subj, rate in weak_subjects]
        })
        
        for subj, rate in weak_subjects:
            recommendations.append({
                'priority': 'high',
                'subject': subj,
                'action': 'Intervention urgente',
                'detail': f'Taux de réussite très faible ({rate:.1f}%). Actions: revoir méthode d\'enseignement, cours de soutien intensif, analyser difficultés élèves.'
            })
    
    # Matières nécessitant attention (50% < taux < 65%)
    attention_subjects = [(subject_labels[i], subject_rates[i]) for i in range(len(subject_rates)) if 50 <= subject_rates[i] < 65]
    if attention_subjects:
        for subj, rate in attention_subjects:
            recommendations.append({
                'priority': 'medium',
                'subject': subj,
                'action': 'Soutien pédagogique',
                'detail': f'Taux de réussite modéré ({rate:.1f}%). Actions: mettre en place tutorat, exercices supplémentaires, suivi individualisé.'
            })
    
    # Performance globale
    if subject_rates:
        avg_rate = sum(subject_rates) / len(subject_rates)
        if avg_rate > 75:
            insights.append({
                'type': 'success',
                'title': 'Performance Globale Excellente',
                'items': [f'Taux moyen de réussite: {avg_rate:.1f}%']
            })
        elif avg_rate < 60:
            recommendations.append({
                'priority': 'high',
                'subject': 'Global',
                'action': 'Révision stratégie pédagogique',
                'detail': f'Performance globale faible ({avg_rate:.1f}%). Envisager: formation enseignants, révision programmes, diagnostic approfondi.'
            })
    
    context = {
        'subject_labels': json.dumps(subject_labels),
        'subject_data': json.dumps(subject_data),
        'subject_rates': json.dumps(subject_rates),
        'insights': insights,
        'recommendations': recommendations,
    }
    return render(request, 'analytics/academic_report.html', context)


@login_required
@user_passes_test(is_admin)
def attendance_stats(request):
    """Statistiques de présence avec détection d'étudiants à risque"""
    
    # Tendance de présence sur les 30 derniers jours
    thirty_days_ago = timezone.now().date() - timedelta(days=30)
    daily_attendance = StudentAttendance.objects.filter(date__gte=thirty_days_ago) \
        .values('date') \
        .annotate(
            total=Count('id'),
            present=Count('id', filter=Q(status='present'))
        ) \
        .order_by('date')
        
    dates = [item['date'].strftime('%Y-%m-%d') for item in daily_attendance]
    rates = [(item['present'] / item['total'] * 100) if item['total'] > 0 else 0 for item in daily_attendance]
    
    # === Détection étudiants à risque ===
    students_at_risk = []
    
    # Calculer taux de présence par étudiant (30 derniers jours)
    student_attendance = StudentAttendance.objects.filter(date__gte=thirty_days_ago) \
        .values('student__user_profile__user__first_name', 'student__user_profile__user__last_name', 'student__current_class__class_name', 'student_id') \
        .annotate(
            total=Count('id'),
            present=Count('id', filter=Q(status='present'))
        )
    
    for item in student_attendance:
        if item['total'] > 0:
            rate = (item['present'] / item['total'] * 100)
            if rate < 80:  # Seuil d'alerte
                students_at_risk.append({
                    'name': f"{item['student__user_profile__user__first_name']} {item['student__user_profile__user__last_name']}",
                    'class': item['student__current_class__class_name'] or 'N/A',
                    'rate': round(rate, 1),
                    'days_total': item['total'],
                    'days_present': item['present'],
                    'risk_level': 'critical' if rate < 60 else 'high' if rate < 70 else 'medium'
                })
    
    # Trier par taux de présence croissant
    students_at_risk.sort(key=lambda x: x['rate'])
    
    # === Analyse par classe ===
    class_attendance = StudentAttendance.objects.filter(date__gte=thirty_days_ago) \
        .values('class_name__class_name') \
        .annotate(
            total=Count('id'),
            present=Count('id', filter=Q(status='present'))
        )
    
    class_stats = []
    problem_classes = []
    
    for item in class_attendance:
        if item['total'] > 0 and item['class_name__class_name']:
            rate = (item['present'] / item['total'] * 100)
            class_stats.append({
                'name': item['class_name__class_name'],
                'rate': round(rate, 1),
                'total': item['total'],
                'present': item['present']
            })
            
            if rate < 80:
                problem_classes.append({
                    'name': item['class_name__class_name'],
                    'rate': round(rate, 1)
                })
    
    # Trier par taux
    class_stats.sort(key=lambda x: x['rate'], reverse=True)
    
    # === Recommandations ===
    recommendations = []
    
    if students_at_risk:
        critical_count = sum(1 for s in students_at_risk if s['risk_level'] == 'critical')
        if critical_count > 0:
            recommendations.append({
                'priority': 'urgent',
                'title': f'{critical_count} étudiant(s) en situation critique',
                'action': 'Convoquer immédiatement parents et étudiants, mettre en place plan de suivi personnalisé'
            })
        
        if len(students_at_risk) > 10:
            recommendations.append({
                'priority': 'high',
                'title': 'Nombre élevé d\'absences',
                'action': 'Analyser causes systémiques (transport, conditions sanitaires, climat scolaire)'
            })
    
    if problem_classes:
        recommendations.append({
            'priority': 'high',
            'title': f'{len(problem_classes)} classe(s) avec taux de présence < 80%',
            'action': f"Classes concernées: {', '.join([c['name'] for c in problem_classes])}. Investigation nécessaire."
        })
    
    # Moyenne globale
    avg_rate = sum(rates) / len(rates) if rates else 0
    
    context = {
        'dates': json.dumps(dates),
        'rates': json.dumps(rates),
        'avg_rate': round(avg_rate, 1),
        'students_at_risk': students_at_risk[:20],  # Top 20
        'total_at_risk': len(students_at_risk),
        'class_stats': class_stats,
        'recommendations': recommendations,
    }
    return render(request, 'analytics/attendance_report.html', context)
"""
New Business Intelligence features for predictive analytics, 
automated alerts, and report exports.
"""

@login_required
@user_passes_test(is_admin)
def predictive_analytics(request):
    """Prédictions et tendances basées sur l'historique"""
    from django.db.models.functions import TruncMonth
    from datetime import date
    from dateutil.relativedelta import relativedelta
    
    today = timezone.now().date()
    one_year_ago = today - timedelta(days=365)
    
    # Tendance des admissions (12 derniers mois)
    monthly_admissions = Student.objects.filter(
        admission_date__gte=one_year_ago
    ).annotate(
        month=TruncMonth('admission_date')
    ).values('month').annotate(
        count=Count('id')
    ).order_by('month')
    
    admission_months = [item['month'].strftime('%Y-%m') for item in monthly_admissions]
    admission_counts = [item['count'] for item in monthly_admissions]
    
    # Simple linear regression pour prédiction
    if len(admission_counts) >= 3:
        from statistics import mean
        # Calculer tendance moyenne
        avg_growth = sum(admission_counts[-3:]) / 3 if len(admission_counts) >= 3 else 0
        # Prédiction pour les 3 prochains mois
        predicted_months = []
        predicted_counts = []
        for i in range(1, 4):
            next_month = today + relativedelta(months=i)
            predicted_months.append(next_month.strftime('%Y-%m'))
            predicted_counts.append(round(avg_growth * (1 + 0.05 * i)))  # 5% growth estimate
    else:
        predicted_months = []
        predicted_counts = []
    
    # Prédiction taux de présence
    thirty_days_ago = today - timedelta(days=30)
    daily_rates = []
    for i in range(30):
        day = thirty_days_ago + timedelta(days=i)
        day_attendance = StudentAttendance.objects.filter(date=day)
        total = day_attendance.count()
        present = day_attendance.filter(status='present').count()
        if total > 0:
            daily_rates.append((day.strftime('%Y-%m-%d'), (present / total) * 100))
    
    dates = [item[0] for item in daily_rates]
    rates = [item[1] for item in daily_rates]
    
    # Moyenne mobile
    if len(rates) >= 7:
        moving_avg = []
        for i in range(len(rates)):
            if i >= 6:
                moving_avg.append(sum(rates[i-6:i+1]) / 7)
            else:
                moving_avg.append(None)
    else:
        moving_avg = []
    
    # Insights prédictifs
    predictions = []
    
    if predicted_counts:
        total_predicted = sum(predicted_counts)
        current_avg = sum(admission_counts[-3:]) / 3 if len(admission_counts) >= 3 else 0
        growth_rate = ((total_predicted / 3 - current_avg) / current_avg * 100) if current_avg > 0 else 0
        
        if growth_rate > 10:
            predictions.append({
                'type': 'success',
                'icon': 'chart-line',
                'title': 'Croissance prévue des effectifs',
                'detail': f'Augmentation estimée de {growth_rate:.1f}% sur les 3 prochains mois. Prévoir capacités supplémentaires.'
            })
        elif growth_rate < -10:
            predictions.append({
                'type': 'warning',
                'icon': 'exclamation-triangle',
                'title': 'Baisse prévue des effectifs',
                'detail': f'Diminution estimée de {abs(growth_rate):.1f}%. Intensifier campagne de recrutement.'
            })
    
    # Prédiction présence
    if rates:
        recent_avg = sum(rates[-7:]) / min(7, len(rates))
        if recent_avg < 80:
            predictions.append({
                'type': 'danger',
                'icon': 'user-times',
                'title': 'Alerte tendance présence',
                'detail': f'Taux de présence en baisse (moyenne 7 jours: {recent_avg:.1f}%). Action immédiate requise.'
            })
    
    context = {
        'admission_months': json.dumps(admission_months),
        'admission_counts': json.dumps(admission_counts),
        'predicted_months': json.dumps(predicted_months),
        'predicted_counts': json.dumps(predicted_counts),
        'attendance_dates': json.dumps(dates),
        'attendance_rates': json.dumps(rates),
        'moving_avg': json.dumps(moving_avg),
        'predictions': predictions,
    }
    return render(request, 'analytics/predictive.html', context)


@login_required
@user_passes_test(is_admin)
def alerts_center(request):
    """Centre de toutes les alertes système"""
    
    today = timezone.now().date()
    thirty_days_ago = today - timedelta(days=30)
    
    all_alerts = []
    
    # === ALERTES PRÉSENCE ===
    # Étudiants absents fréquemment
    student_attendance = StudentAttendance.objects.filter(date__gte=thirty_days_ago) \
        .values('student_id', 'student__user_profile__user__first_name', 'student__user_profile__user__last_name') \
        .annotate(
            total=Count('id'),
            present=Count('id', filter=Q(status='present'))
        )
    
    for item in student_attendance:
        if item['total'] > 0:
            rate = (item['present'] / item['total'] * 100)
            if rate < 70:
                all_alerts.append({
                    'category': 'Présence',
                    'priority': 'high' if rate < 50 else 'medium',
                    'student': f"{item['student__user_profile__user__first_name']} {item['student__user_profile__user__last_name']}",
                    'message': f'Taux de présence: {rate:.1f}%',
                    'action': 'Convoquer parents et élève',
                    'date': today
                })
    
    # === ALERTES PERFORMANCE ===
    # Étudiants en échec
    recent_assessments = Assessment.objects.filter(date_conducted__gte=thirty_days_ago)
    student_performance = recent_assessments.values(
        'student_id', 
        'student__user_profile__user__first_name', 
        'student__user_profile__user__last_name'
    ).annotate(
        avg_percentage=Avg(models.F('marks_obtained') / models.F('maximum_marks') * 100)
    )
    
    for item in student_performance:
        if item['avg_percentage'] < 50:
            all_alerts.append({
                'category': 'Académique',
                'priority': 'high',
                'student': f"{item['student__user_profile__user__first_name']} {item['student__user_profile__user__last_name']}",
                'message': f'Performance moyenne: {item["avg_percentage"]:.1f}%',
                'action': 'Soutien pédagogique urgent',
                'date': today
            })
    
    # === ALERTES SYSTÈME ===
    # Classes surchargées
    from academic.models import Class
    classes = Class.objects.filter(is_active=True)
    for cls in classes:
        student_count = Student.objects.filter(current_class=cls, is_active=True).count()
        if hasattr(cls, 'class_capacity') and cls.class_capacity > 0:
            occupation = (student_count / cls.class_capacity * 100)
            if occupation > 95:
                all_alerts.append({
                    'category': 'Infrastructure',
                    'priority': 'medium',
                    'student': f'Classe {cls.class_name}',
                    'message': f'Occupation: {occupation:.0f}%',
                    'action': 'Envisager ouverture nouvelle section',
                    'date': today
                })
    
    # Trier par priorité
    priority_order = {'high': 0, 'medium': 1, 'low': 2}
    all_alerts.sort(key=lambda x: (priority_order.get(x['priority'], 3), x['date']), reverse=True)
    
    # Statistiques
    stats = {
        'total': len(all_alerts),
        'high': sum(1 for a in all_alerts if a['priority'] == 'high'),
        'medium': sum(1 for a in all_alerts if a['priority'] == 'medium'),
        'categories': {
            'Présence': sum(1 for a in all_alerts if a['category'] == 'Présence'),
            'Académique': sum(1 for a in all_alerts if a['category'] == 'Académique'),
            'Infrastructure': sum(1 for a in all_alerts if a['category'] == 'Infrastructure'),
        }
    }
    
    context = {
        'alerts': all_alerts[:50],  # Limit to 50 most critical
        'stats': stats,
    }
    return render(request, 'analytics/alerts_center.html', context)


@login_required
@user_passes_test(is_admin)
def export_report(request, report_type):
    """Export reports as CSV or PDF"""
    from django.http import HttpResponse
    import csv
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report_{timezone.now().date()}.csv"'
    
    writer = csv.writer(response)
    
    if report_type == 'academic':
        # Export academic performance
        writer.writerow(['Matière', 'Moyenne', 'Taux de Réussite %'])
        
        subject_performance = Assessment.objects.values('subject__subject_name').annotate(
            avg_score=Avg('marks_obtained'),
            avg_total=Avg('maximum_marks')
        )
        
        for item in subject_performance:
            if item['subject__subject_name']:
                rate = (item['avg_score'] / item['avg_total'] * 100) if item['avg_total'] > 0 else 0
                writer.writerow([
                    item['subject__subject_name'],
                    f"{item['avg_score']:.2f}",
                    f"{rate:.1f}"
                ])
    
    elif report_type == 'attendance':
        # Export attendance stats
        writer.writerow(['Étudiant', 'Classe', 'Jours Total', 'Jours Présent', 'Taux %'])
        
        thirty_days_ago = timezone.now().date() - timedelta(days=30)
        student_attendance = StudentAttendance.objects.filter(date__gte=thirty_days_ago) \
            .values(
                'student__user_profile__user__first_name',
                'student__user_profile__user__last_name',
                'student__current_class__class_name'
            ).annotate(
                total=Count('id'),
                present=Count('id', filter=Q(status='present'))
            )
        
        for item in student_attendance:
            rate = (item['present'] / item['total'] * 100) if item['total'] > 0 else 0
            writer.writerow([
                f"{item['student__user_profile__user__first_name']} {item['student__user_profile__user__last_name']}",
                item['student__current_class__class_name'] or 'N/A',
                item['total'],
                item['present'],
                f"{rate:.1f}"
            ])
    
    elif report_type == 'enrollment':
        # Export enrollment data
        writer.writerow(['Numéro Admission', 'Nom Complet', 'Classe', 'Date Admission', 'Statut'])
        
        students = Student.objects.filter(is_active=True).select_related(
            'user_profile__user', 'current_class'
        )
        
        for student in students:
            writer.writerow([
                student.admission_number,
                student.user_profile.user.get_full_name(),
                student.current_class.class_name if student.current_class else 'N/A',
                student.admission_date.strftime('%Y-%m-%d'),
                'Actif' if student.is_active else 'Inactif'
            ])
    
    return response
