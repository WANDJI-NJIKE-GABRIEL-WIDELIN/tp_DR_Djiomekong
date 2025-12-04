from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone
from .models import Announcement, Message, MESSAGE_PRIORITY


@login_required
def notice_list(request):
    """Tableau d'affichage des annonces"""
    user_profile = request.user.profile
    
    # Filtrer les annonces actives
    notices = Announcement.objects.filter(
        is_published=True,
        publish_date__lte=timezone.now()
    ).filter(
        Q(expiry_date__isnull=True) | Q(expiry_date__gte=timezone.now())
    ).order_by('-priority', '-publish_date')
    
    # Filtrer par audience (simplifié pour l'instant)
    # Dans une version plus avancée, on vérifierait le JSONField target_audience
    
    context = {
        'notices': notices,
    }
    return render(request, 'communication/notice_list.html', context)


@login_required
def create_notice(request):
    """Créer une nouvelle annonce"""
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'teacher']:
        messages.error(request, "Permission refusée.")
        return redirect('communication:notice_list')
        
    if request.method == 'POST':
        try:
            Announcement.objects.create(
                title=request.POST.get('title'),
                content=request.POST.get('content'),
                author=request.user,
                priority=request.POST.get('priority', 'normal'),
                target_audience=['all'], # Par défaut pour l'instant
                publish_date=timezone.now(),
                is_published=True
            )
            messages.success(request, "Annonce publiée avec succès.")
            return redirect('communication:notice_list')
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            
    context = {
        'priorities': MESSAGE_PRIORITY,
    }
    return render(request, 'communication/notice_form.html', context)


@login_required
def notice_detail(request, notice_id):
    """Voir une annonce en détail"""
    notice = get_object_or_404(Announcement, id=notice_id)
    return render(request, 'communication/notice_detail.html', {'notice': notice})


@login_required
def inbox(request):
    """Boîte de réception"""
    messages_list = Message.objects.filter(
        receiver=request.user
    ).select_related('sender', 'sender__profile').order_by('-sent_date')
    
    context = {
        'messages': messages_list,
        'active_tab': 'inbox'
    }
    return render(request, 'communication/inbox.html', context)


@login_required
def sent_messages(request):
    """Messages envoyés"""
    messages_list = Message.objects.filter(
        sender=request.user
    ).select_related('receiver', 'receiver__profile').order_by('-sent_date')
    
    context = {
        'messages': messages_list,
        'active_tab': 'sent'
    }
    return render(request, 'communication/inbox.html', context)


@login_required
def compose_message(request):
    """Écrire un nouveau message"""
    if request.method == 'POST':
        receiver_id = request.POST.get('receiver')
        subject = request.POST.get('subject')
        content = request.POST.get('content')
        priority = request.POST.get('priority', 'normal')
        
        try:
            receiver = User.objects.get(id=receiver_id)
            Message.objects.create(
                sender=request.user,
                receiver=receiver,
                subject=subject,
                content=content,
                priority=priority
            )
            messages.success(request, "Message envoyé avec succès.")
            return redirect('communication:inbox')
        except User.DoesNotExist:
            messages.error(request, "Destinataire introuvable.")
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            
    # Liste des destinataires potentiels (simplifiée: tous les utilisateurs actifs)
    # Idéalement, filtrer selon le rôle (ex: profs voient élèves, élèves voient profs)
    users = User.objects.filter(is_active=True).exclude(id=request.user.id).select_related('profile')
    
    context = {
        'users': users,
        'priorities': MESSAGE_PRIORITY,
    }
    return render(request, 'communication/compose_message.html', context)


@login_required
def message_detail(request, message_id):
    """Lire un message"""
    message = get_object_or_404(Message, id=message_id)
    
    # Vérification permission
    if request.user != message.sender and request.user != message.receiver:
        messages.error(request, "Permission refusée.")
        return redirect('communication:inbox')
        
    # Marquer comme lu si c'est le destinataire
    if request.user == message.receiver and not message.is_read:
        message.is_read = True
        message.save()
        
    return render(request, 'communication/message_detail.html', {'message': message})
