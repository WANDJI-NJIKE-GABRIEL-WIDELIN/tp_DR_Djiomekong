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
