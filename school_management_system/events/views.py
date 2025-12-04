from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from .models import Event, EVENT_TYPES, EVENT_STATUS

@login_required
def event_list(request):
    """Tableau de bord des événements (Calendrier)"""
    today = timezone.now().date()
    
    # Filtres
    event_type = request.GET.get('type')
    
    # Récupérer les événements futurs et en cours
    events = Event.objects.filter(
        end_date__gte=today
    ).order_by('start_date')
    
    if event_type:
        events = events.filter(event_type=event_type)
        
    # Événements passés (limité aux 5 derniers)
    past_events = Event.objects.filter(
        end_date__lt=today
    ).order_by('-end_date')[:5]
    
    context = {
        'events': events,
        'past_events': past_events,
        'event_types': EVENT_TYPES,
        'selected_type': event_type,
    }
    return render(request, 'events/event_list.html', context)


@login_required
def create_event(request):
    """Créer un nouvel événement"""
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'teacher'] and not user_profile.user.is_superuser:
        messages.error(request, "Permission refusée.")
        return redirect('events:event_list')
        
    if request.method == 'POST':
        try:
            Event.objects.create(
                event_title=request.POST.get('title'),
                event_type=request.POST.get('type'),
                description=request.POST.get('description'),
                organizer=request.user,
                start_date=request.POST.get('start_date'),
                end_date=request.POST.get('end_date'),
                start_time=request.POST.get('start_time'),
                end_time=request.POST.get('end_time'),
                venue=request.POST.get('venue'),
                target_audience=['all'], # Par défaut
                is_public=True
            )
            messages.success(request, "Événement créé avec succès.")
            return redirect('events:event_list')
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            
    context = {
        'event_types': EVENT_TYPES,
    }
    return render(request, 'events/event_form.html', context)


@login_required
def event_detail(request, event_id):
    """Détails d'un événement"""
    event = get_object_or_404(Event, id=event_id)
    return render(request, 'events/event_detail.html', {'event': event})


@login_required
def edit_event(request, event_id):
    """Modifier un événement"""
    event = get_object_or_404(Event, id=event_id)
    
    # Vérification permissions
    if request.user != event.organizer and not request.user.is_superuser:
        messages.error(request, "Vous ne pouvez modifier que vos propres événements.")
        return redirect('events:event_detail', event_id=event.id)
        
    if request.method == 'POST':
        try:
            event.event_title = request.POST.get('title')
            event.event_type = request.POST.get('type')
            event.description = request.POST.get('description')
            event.start_date = request.POST.get('start_date')
            event.end_date = request.POST.get('end_date')
            event.start_time = request.POST.get('start_time')
            event.end_time = request.POST.get('end_time')
            event.venue = request.POST.get('venue')
            event.save()
            
            messages.success(request, "Événement modifié avec succès.")
            return redirect('events:event_detail', event_id=event.id)
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            
    context = {
        'event': event,
        'event_types': EVENT_TYPES,
    }
    return render(request, 'events/event_form.html', context)


@login_required
def delete_event(request, event_id):
    """Supprimer un événement"""
    event = get_object_or_404(Event, id=event_id)
    
    if request.user != event.organizer and not request.user.is_superuser:
        messages.error(request, "Permission refusée.")
        return redirect('events:event_detail', event_id=event.id)
        
    if request.method == 'POST':
        event.delete()
        messages.success(request, "Événement supprimé.")
        return redirect('events:event_list')
        
    return render(request, 'events/delete_confirm.html', {'event': event})
