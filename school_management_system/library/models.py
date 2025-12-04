from django.db import models
from django.contrib.auth.models import User


BOOK_CATEGORIES = (
    ('academic', 'Académique'),
    ('fiction', 'Fiction'),
    ('non_fiction', 'Non-Fiction'),
    ('reference', 'Référence'),
    ('magazine', 'Magazine'),
    ('journal', 'Journal'),
    ('textbook', 'Manuel Scolaire'),
)

BOOK_STATUS = (
    ('available', 'Disponible'),
    ('borrowed', 'Emprunté'),
    ('reserved', 'Réservé'),
    ('lost', 'Perdu'),
    ('damaged', 'Endommagé'),
    ('under_maintenance', 'En Maintenance'),
)

BORROW_STATUS = (
    ('active', 'Actif'),
    ('returned', 'Retourné'),
    ('overdue', 'En Retard'),
    ('lost', 'Perdu'),
    ('renewed', 'Renouvelé'),
)

FINE_STATUS = (
    ('pending', 'En Attente'),
    ('paid', 'Payé'),
    ('waived', 'Annulé'),
    ('partial', 'Partiel'),
)


class Book(models.Model):
    """Livres de la bibliothèque"""
    isbn = models.CharField(max_length=17, unique=True, help_text="ISBN-13")
    title = models.CharField(max_length=300)
    author = models.CharField(max_length=200)
    publisher = models.CharField(max_length=200)
    publication_year = models.IntegerField()
    category = models.CharField(max_length=30, choices=BOOK_CATEGORIES)
    sub_category = models.CharField(max_length=100, blank=True)
    edition = models.CharField(max_length=50, blank=True)
    language = models.CharField(max_length=50, default='Français')
    pages = models.IntegerField()
    description = models.TextField(blank=True)
    cover_image = models.ImageField(upload_to='library/covers/', null=True, blank=True)
    total_copies = models.IntegerField()
    available_copies = models.IntegerField()
    shelf_number = models.CharField(max_length=20)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    purchase_date = models.DateField()
    book_status = models.CharField(max_length=30, choices=BOOK_STATUS, default='available')

    class Meta:
        verbose_name = "Livre"
        verbose_name_plural = "Livres"
        ordering = ['title']

    def __str__(self):
        return f"{self.title} - {self.author}"

    def is_available(self):
        return self.available_copies > 0


class BookIssue(models.Model):
    """Emprunts de livres"""
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='issues')
    borrower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='borrowed_books')
    issued_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='issued_books')
    issue_date = models.DateField(auto_now_add=True)
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
    borrow_status = models.CharField(max_length=20, choices=BORROW_STATUS, default='active')
    renewal_count = models.IntegerField(default=0)
    fine_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    fine_status = models.CharField(max_length=20, choices=FINE_STATUS, default='pending')
    remarks = models.TextField(blank=True)

    class Meta:
        verbose_name = "Emprunt"
        verbose_name_plural = "Emprunts"
        ordering = ['-issue_date']

    def __str__(self):
        return f"{self.book.title} - {self.borrower.username}"

    def calculate_fine(self):
        """Calculer l'amende pour retard"""
        from datetime import date
        if self.return_date and self.return_date > self.due_date:
            days_late = (self.return_date - self.due_date).days
            self.fine_amount = days_late * 5  # 5€ par jour de retard
            self.save()


class BookReservation(models.Model):
    """Réservations de livres"""
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reservations')
    reserved_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='book_reservations')
    reservation_date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField()
    status = models.CharField(max_length=20, default='active')
    priority = models.IntegerField(default=0)

    class Meta:
        verbose_name = "Réservation"
        verbose_name_plural = "Réservations"
        ordering = ['priority', 'reservation_date']

    def __str__(self):
        return f"{self.book.title} - {self.reserved_by.username}"
