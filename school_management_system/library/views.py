from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta
from .models import Book, BookIssue, BOOK_CATEGORIES


@login_required
def book_list(request):
    """Catalogue des livres"""
    # Filtres
    query = request.GET.get('q')
    category = request.GET.get('category')
    
    books = Book.objects.all().order_by('title')
    
    if query:
        books = books.filter(
            Q(title__icontains=query) | 
            Q(author__icontains=query) |
            Q(isbn__icontains=query)
        )
        
    if category:
        books = books.filter(category=category)
        
    context = {
        'books': books,
        'categories': BOOK_CATEGORIES,
        'query': query,
        'selected_category': category,
    }
    return render(request, 'library/book_list.html', context)


@login_required
def add_book(request):
    """Ajouter un livre"""
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'librarian']: # Assuming 'librarian' type or admin
        if not user_profile.user.is_superuser: # Fallback for admin check
            messages.error(request, "Permission refusée.")
            return redirect('library:book_list')
        
    if request.method == 'POST':
        try:
            total_copies = int(request.POST.get('total_copies'))
            Book.objects.create(
                title=request.POST.get('title'),
                author=request.POST.get('author'),
                isbn=request.POST.get('isbn'),
                publisher=request.POST.get('publisher'),
                publication_year=request.POST.get('publication_year'),
                category=request.POST.get('category'),
                pages=request.POST.get('pages'),
                total_copies=total_copies,
                available_copies=total_copies, # Initialement tous disponibles
                shelf_number=request.POST.get('shelf_number'),
                price=request.POST.get('price'),
                purchase_date=request.POST.get('purchase_date'),
                description=request.POST.get('description'),
                language=request.POST.get('language', 'Français')
            )
            messages.success(request, "Livre ajouté avec succès.")
            return redirect('library:book_list')
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            
    context = {
        'categories': BOOK_CATEGORIES,
    }
    return render(request, 'library/book_form.html', context)


@login_required
def book_detail(request, book_id):
    """Détails d'un livre"""
    book = get_object_or_404(Book, id=book_id)
    active_issues = BookIssue.objects.filter(book=book, borrow_status='active')
    
    context = {
        'book': book,
        'active_issues': active_issues,
    }
    return render(request, 'library/book_detail.html', context)


@login_required
def issue_book(request):
    """Emprunter un livre"""
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'librarian'] and not user_profile.user.is_superuser:
        messages.error(request, "Permission refusée.")
        return redirect('library:book_list')
        
    if request.method == 'POST':
        book_id = request.POST.get('book')
        user_id = request.POST.get('user')
        due_date = request.POST.get('due_date')
        
        try:
            book = Book.objects.get(id=book_id)
            borrower = User.objects.get(id=user_id)
            
            if book.available_copies < 1:
                messages.error(request, "Ce livre n'est plus disponible.")
                return redirect('library:issue_book')
                
            # Créer l'emprunt
            BookIssue.objects.create(
                book=book,
                borrower=borrower,
                issued_by=request.user,
                due_date=due_date
            )
            
            # Décrémenter le stock
            book.available_copies -= 1
            if book.available_copies == 0:
                book.book_status = 'borrowed'
            book.save()
            
            messages.success(request, "Livre emprunté avec succès.")
            return redirect('library:active_issues')
            
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            
    # Données pour le formulaire
    books = Book.objects.filter(available_copies__gt=0)
    users = User.objects.filter(is_active=True).exclude(is_superuser=True)
    default_due_date = timezone.now().date() + timedelta(days=14) # 2 semaines par défaut
    
    context = {
        'books': books,
        'users': users,
        'default_due_date': default_due_date,
    }
    return render(request, 'library/issue_book.html', context)


@login_required
def return_book(request, issue_id):
    """Retourner un livre"""
    issue = get_object_or_404(BookIssue, id=issue_id)
    
    user_profile = request.user.profile
    if user_profile.user_type not in ['admin', 'librarian'] and not user_profile.user.is_superuser:
        messages.error(request, "Permission refusée.")
        return redirect('library:active_issues')
        
    if request.method == 'POST':
        try:
            issue.return_date = timezone.now().date()
            issue.borrow_status = 'returned'
            
            # Calculer l'amende si nécessaire
            issue.calculate_fine()
            issue.save()
            
            # Incrémenter le stock
            book = issue.book
            book.available_copies += 1
            if book.book_status == 'borrowed':
                book.book_status = 'available'
            book.save()
            
            messages.success(request, "Livre retourné avec succès.")
            return redirect('library:active_issues')
            
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
            
    return render(request, 'library/return_book_confirm.html', {'issue': issue})


@login_required
def active_issues(request):
    """Liste des emprunts actifs"""
    issues = BookIssue.objects.filter(borrow_status='active').select_related('book', 'borrower').order_by('due_date')
    
    # Marquer les retards pour l'affichage
    today = timezone.now().date()
    for issue in issues:
        issue.is_overdue = issue.due_date < today
        
    context = {
        'issues': issues,
    }
    return render(request, 'library/active_issues.html', context)
