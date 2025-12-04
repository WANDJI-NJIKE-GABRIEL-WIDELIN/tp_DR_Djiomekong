from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Timetable, DAY_CHOICES, PERIOD_TYPES
from academic.models import Class, Subject
from accounts.models import Teacher


@login_required
def timetable_list(request):
    """Liste des emplois du temps"""
    classes = Class.objects.filter(is_active=True).order_by('class_name')
    teachers = Teacher.objects.filter(user_profile__user__is_active=True).select_related('user_profile__user')
    
    # Filtres
    class_filter = request.GET.get('class')
    teacher_filter = request.GET.get('teacher')
    day_filter = request.GET.get('day')
    
    timetables = Timetable.objects.select_related(
        'class_name', 'subject', 'teacher__user_profile__user'
    ).filter(is_active=True).order_by('day', 'start_time')
    
    if class_filter:
        timetables = timetables.filter(class_name_id=class_filter)
    if teacher_filter:
        timetables = timetables.filter(teacher_id=teacher_filter)
    if day_filter:
        timetables = timetables.filter(day=day_filter)
    
    context = {
        'timetables': timetables[:100],  # Limiter pour la performance
        'classes': classes,
        'teachers': teachers,
        'days': DAY_CHOICES,
        'class_filter': class_filter,
        'teacher_filter': teacher_filter,
        'day_filter': day_filter,
    }
    return render(request, 'timetable/timetable_list.html', context)


@login_required
def create_timetable_entry(request):
    """Créer une entrée d'emploi du temps"""
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'teacher']:
        messages.error(request, "Vous n'avez pas la permission de modifier l'emploi du temps.")
        return redirect('timetable:timetable_list')
    
    if request.method == 'POST':
        class_id = request.POST.get('class')
        day = request.POST.get('day')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        subject_id = request.POST.get('subject')
        teacher_id = request.POST.get('teacher')
        room_number = request.POST.get('room_number')
        period_type = request.POST.get('period_type', 'lecture')
        
        try:
            # Vérification des conflits
            
            # 1. Conflit de classe: La classe a déjà un cours à cette heure
            class_conflict = Timetable.objects.filter(
                class_name_id=class_id,
                day=day,
                is_active=True
            ).filter(
                Q(start_time__lt=end_time, end_time__gt=start_time)
            ).exists()
            
            if class_conflict:
                messages.error(request, 'Conflit: Cette classe a déjà un cours à cet horaire.')
                return redirect('timetable:create_timetable_entry')
            
            # 2. Conflit d\'enseignant: L\'enseignant a déjà un cours
            if teacher_id:
                teacher_conflict = Timetable.objects.filter(
                    teacher_id=teacher_id,
                    day=day,
                    is_active=True
                ).filter(
                    Q(start_time__lt=end_time, end_time__gt=start_time)
                ).exists()
                
                if teacher_conflict:
                    messages.error(request, 'Conflit: Cet enseignant a déjà un cours à cet horaire.')
                    return redirect('timetable:create_timetable_entry')
            
            # 3. Conflit de salle: La salle est déjà occupée
            if room_number:
                room_conflict = Timetable.objects.filter(
                    room_number=room_number,
                    day=day,
                    is_active=True
                ).filter(
                    Q(start_time__lt=end_time, end_time__gt=start_time)
                ).exists()
                
                if room_conflict:
                    messages.error(request, f'Conflit: La salle {room_number} est déjà occupée à cet horaire.')
                    return redirect('timetable:create_timetable_entry')
            
            # Création
            Timetable.objects.create(
                class_name_id=class_id,
                day=day,
                start_time=start_time,
                end_time=end_time,
                subject_id=subject_id if subject_id else None,
                teacher_id=teacher_id if teacher_id else None,
                room_number=room_number,
                period_type=period_type,
                period_number=1 # Simplification, à calculer si nécessaire
            )
            
            messages.success(request, 'Entrée ajoutée avec succès.')
            return redirect('timetable:class_timetable', class_id=class_id)
            
        except Exception as e:
            messages.error(request, f'Erreur: {str(e)}')
            return redirect('timetable:create_timetable_entry')
    
    classes = Class.objects.filter(is_active=True)
    subjects = Subject.objects.filter(is_active=True)
    teachers = Teacher.objects.filter(user_profile__user__is_active=True)
    
    context = {
        'classes': classes,
        'subjects': subjects,
        'teachers': teachers,
        'days': DAY_CHOICES,
        'period_types': PERIOD_TYPES,
    }
    return render(request, 'timetable/timetable_form.html', context)


@login_required
def class_timetable(request, class_id):
    """Voir l'emploi du temps d'une classe"""
    class_obj = get_object_or_404(Class, id=class_id)
    
    entries = Timetable.objects.filter(
        class_name=class_obj,
        is_active=True
    ).select_related('subject', 'teacher__user_profile__user').order_by('day', 'start_time')
    
    # Organiser par jour pour l'affichage
    timetable_by_day = {}
    for day_code, day_name in DAY_CHOICES:
        timetable_by_day[day_code] = {
            'name': day_name,
            'entries': []
        }
    
    for entry in entries:
        if entry.day in timetable_by_day:
            timetable_by_day[entry.day]['entries'].append(entry)
            
    context = {
        'class': class_obj,
        'timetable_by_day': timetable_by_day,
    }
    return render(request, 'timetable/class_timetable.html', context)


@login_required
def teacher_timetable(request, teacher_id=None):
    """Voir l'emploi du temps d'un enseignant"""
    if teacher_id:
        teacher = get_object_or_404(Teacher, id=teacher_id)
    else:
        # Si pas d'ID, essayer de prendre l'enseignant connecté
        if hasattr(request.user.profile, 'teacher'):
            teacher = request.user.profile.teacher
        else:
            messages.error(request, "Enseignant non spécifié.")
            return redirect('timetable:timetable_list')
            
    entries = Timetable.objects.filter(
        teacher=teacher,
        is_active=True
    ).select_related('class_name', 'subject').order_by('day', 'start_time')
    
    # Organiser par jour
    timetable_by_day = {}
    for day_code, day_name in DAY_CHOICES:
        timetable_by_day[day_code] = {
            'name': day_name,
            'entries': []
        }
    
    for entry in entries:
        if entry.day in timetable_by_day:
            timetable_by_day[entry.day]['entries'].append(entry)
            
    context = {
        'teacher': teacher,
        'timetable_by_day': timetable_by_day,
    }
    return render(request, 'timetable/teacher_timetable.html', context)


@login_required
def delete_timetable_entry(request, entry_id):
    """Supprimer une entrée"""
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'teacher']:
        messages.error(request, "Permission refusée.")
        return redirect('timetable:timetable_list')
        
    entry = get_object_or_404(Timetable, id=entry_id)
    class_id = entry.class_name.id
    entry.delete()
    
    messages.success(request, "Entrée supprimée.")
    return redirect('timetable:class_timetable', class_id=class_id)
