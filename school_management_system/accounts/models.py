from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from PIL import Image
import os


# Choix globaux
USER_TYPES = (
    ('admin', 'Administrateur'),
    ('teacher', 'Enseignant'),
    ('student', 'Élève'),
    ('parent', 'Parent'),
    ('staff', 'Personnel'),
    ('librarian', 'Bibliothécaire'),
    ('hr', 'Responsable RH'),
)

GENDER_CHOICES = (
    ('M', 'Masculin'),
    ('F', 'Féminin'),
    ('O', 'Autre'),
)

BLOOD_GROUP_CHOICES = (
    ('A+', 'A+'), ('A-', 'A-'),
    ('B+', 'B+'), ('B-', 'B-'),
    ('O+', 'O+'), ('O-', 'O-'),
    ('AB+', 'AB+'), ('AB-', 'AB-'),
)

STATUS_CHOICES = (
    ('active', 'Actif'),
    ('inactive', 'Inactif'),
    ('suspended', 'Suspendu'),
    ('graduated', 'Diplômé'),
    ('transferred', 'Transféré'),
)

DEPARTMENTS = (
    ('teaching', 'Enseignement'),
    ('administration', 'Administration'),
    ('accounts', 'Comptabilité'),
    ('library', 'Bibliothèque'),
    ('sports', 'Sports'),
    ('maintenance', 'Maintenance'),
    ('transport', 'Transport'),
    ('medical', 'Médical'),
    ('security', 'Sécurité'),
)

DESIGNATIONS = (
    ('principal', 'Directeur'),
    ('vice_principal', 'Directeur Adjoint'),
    ('hod', 'Chef de Département'),
    ('teacher', 'Enseignant'),
    ('librarian', 'Bibliothécaire'),
    ('accountant', 'Comptable'),
    ('clerk', 'Employé de Bureau'),
    ('peon', 'Agent de Service'),
    ('driver', 'Chauffeur'),
    ('nurse', 'Infirmier'),
    ('guard', 'Gardien'),
)

EMPLOYMENT_TYPES = (
    ('full_time', 'Temps Plein'),
    ('part_time', 'Temps Partiel'),
    ('contract', 'Contrat'),
    ('temporary', 'Temporaire'),
    ('volunteer', 'Bénévole'),
)

WORK_SHIFTS = (
    ('morning', 'Matin'),
    ('evening', 'Soir'),
    ('night', 'Nuit'),
    ('flexible', 'Flexible'),
)

RELATIONSHIP_TYPES = (
    ('father', 'Père'),
    ('mother', 'Mère'),
    ('guardian', 'Tuteur'),
    ('grandparent', 'Grand-parent'),
    ('sibling', 'Frère/Sœur'),
    ('other', 'Autre'),
)

NOTIFICATION_PREFERENCES = (
    ('email', 'Email'),
    ('sms', 'SMS'),
    ('push', 'Notification Push'),
    ('all', 'Tous'),
    ('none', 'Aucun'),
)

AUTHORIZATION_LEVELS = (
    ('standard', 'Standard'),
    ('emergency_only', 'Urgence Seulement'),
    ('full', 'Complet'),
)


class UserProfile(models.Model):
    """Profil utilisateur étendu"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    user_type = models.CharField(max_length=20, choices=USER_TYPES)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    phone_number = models.CharField(max_length=15, validators=[
        RegexValidator(regex=r'^\+?1?\d{9,15}$', 
                      message="Le numéro de téléphone doit être au format: '+999999999'. Jusqu'à 15 chiffres autorisés.")
    ])
    address = models.TextField()
    emergency_contact = models.CharField(max_length=15)
    profile_picture = models.ImageField(upload_to='profiles/', null=True, blank=True)
    profile_picture_thumbnail = models.ImageField(upload_to='profiles/thumbnails/', null=True, blank=True)
    profile_picture_medium = models.ImageField(upload_to='profiles/medium/', null=True, blank=True)
    id_proof_front = models.ImageField(upload_to='documents/id_proofs/', null=True, blank=True)
    id_proof_back = models.ImageField(upload_to='documents/id_proofs/', null=True, blank=True)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUP_CHOICES, null=True, blank=True)
    medical_info = models.TextField(blank=True, help_text="Informations médicales importantes")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Profil Utilisateur"
        verbose_name_plural = "Profils Utilisateurs"

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.get_user_type_display()}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        
        # Créer les miniatures si une photo de profil existe
        if self.profile_picture:
            self.create_thumbnails()

    def create_thumbnails(self):
        """Créer des miniatures de différentes tailles"""
        if not self.profile_picture:
            return

        img = Image.open(self.profile_picture.path)
        
        # Miniature (100x100)
        if img.height > 100 or img.width > 100:
            output_size = (100, 100)
            img.thumbnail(output_size, Image.Resampling.LANCZOS)
            thumb_path = self.profile_picture.path.replace('profiles/', 'profiles/thumbnails/')
            os.makedirs(os.path.dirname(thumb_path), exist_ok=True)
            img.save(thumb_path)
        
        # Medium (300x300)
        img = Image.open(self.profile_picture.path)
        if img.height > 300 or img.width > 300:
            output_size = (300, 300)
            img.thumbnail(output_size, Image.Resampling.LANCZOS)
            medium_path = self.profile_picture.path.replace('profiles/', 'profiles/medium/')
            os.makedirs(os.path.dirname(medium_path), exist_ok=True)
            img.save(medium_path)


class Student(models.Model):
    """Modèle pour les étudiants"""
    user_profile = models.OneToOneField(UserProfile, on_delete=models.CASCADE, related_name='student')
    admission_number = models.CharField(max_length=50, unique=True)
    roll_number = models.CharField(max_length=20)
    current_class = models.ForeignKey('academic.Class', on_delete=models.SET_NULL, null=True, related_name='students')
    section = models.CharField(max_length=10)
    academic_year = models.CharField(max_length=20, default='2024-2025')
    admission_date = models.DateField()
    is_active = models.BooleanField(default=True)
    student_photo = models.ImageField(upload_to='photos/students/', null=True, blank=True)
    student_photo_thumbnail = models.ImageField(upload_to='photos/students/thumbnails/', null=True, blank=True)
    student_photo_medium = models.ImageField(upload_to='photos/students/medium/', null=True, blank=True)
    parent_authorization_photo = models.ImageField(upload_to='documents/authorizations/', null=True, blank=True)
    birth_certificate = models.ImageField(upload_to='documents/certificates/', null=True, blank=True)
    previous_school_certificate = models.ImageField(upload_to='documents/certificates/', null=True, blank=True)

    class Meta:
        verbose_name = "Étudiant"
        verbose_name_plural = "Étudiants"
        ordering = ['admission_number']

    def __str__(self):
        return f"{self.admission_number} - {self.user_profile.user.get_full_name()}"

    def get_full_name(self):
        return self.user_profile.user.get_full_name()


class Teacher(models.Model):
    """Modèle pour les enseignants"""
    user_profile = models.OneToOneField(UserProfile, on_delete=models.CASCADE, related_name='teacher')
    employee_id = models.CharField(max_length=50, unique=True)
    department = models.CharField(max_length=50, choices=DEPARTMENTS)
    designation = models.CharField(max_length=50, choices=DESIGNATIONS)
    qualification = models.CharField(max_length=200)
    specialization = models.CharField(max_length=200)
    experience = models.DecimalField(max_digits=5, decimal_places=2, help_text="Années d'expérience")
    join_date = models.DateField()
    salary = models.DecimalField(max_digits=10, decimal_places=2)
    is_class_teacher = models.BooleanField(default=False)
    teacher_photo = models.ImageField(upload_to='photos/teachers/', null=True, blank=True)
    teacher_photo_thumbnail = models.ImageField(upload_to='photos/teachers/thumbnails/', null=True, blank=True)
    teacher_photo_medium = models.ImageField(upload_to='photos/teachers/medium/', null=True, blank=True)
    qualification_certificate = models.ImageField(upload_to='documents/qualifications/', null=True, blank=True)
    experience_certificate = models.ImageField(upload_to='documents/experience/', null=True, blank=True)
    id_card_photo = models.ImageField(upload_to='documents/id_cards/', null=True, blank=True)

    class Meta:
        verbose_name = "Enseignant"
        verbose_name_plural = "Enseignants"
        ordering = ['employee_id']

    def __str__(self):
        return f"{self.employee_id} - {self.user_profile.user.get_full_name()}"

    def get_full_name(self):
        return self.user_profile.user.get_full_name()


class Staff(models.Model):
    """Modèle pour le personnel non-enseignant"""
    user_profile = models.OneToOneField(UserProfile, on_delete=models.CASCADE, related_name='staff')
    employee_id = models.CharField(max_length=50, unique=True)
    department = models.CharField(max_length=50, choices=DEPARTMENTS)
    designation = models.CharField(max_length=100)
    employment_type = models.CharField(max_length=20, choices=EMPLOYMENT_TYPES)
    join_date = models.DateField()
    work_shift = models.CharField(max_length=20, choices=WORK_SHIFTS)
    salary = models.DecimalField(max_digits=10, decimal_places=2)
    bank_account = models.CharField(max_length=50, blank=True)
    bank_name = models.CharField(max_length=100, blank=True)
    ifsc_code = models.CharField(max_length=20, blank=True)
    pan_number = models.CharField(max_length=20, blank=True)
    aadhar_number = models.CharField(max_length=20, blank=True)
    staff_photo = models.ImageField(upload_to='photos/staff/', null=True, blank=True)
    staff_photo_thumbnail = models.ImageField(upload_to='photos/staff/thumbnails/', null=True, blank=True)
    staff_photo_medium = models.ImageField(upload_to='photos/staff/medium/', null=True, blank=True)
    staff_id_card = models.ImageField(upload_to='documents/staff_id/', null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Personnel"
        verbose_name_plural = "Personnel"
        ordering = ['employee_id']

    def __str__(self):
        return f"{self.employee_id} - {self.user_profile.user.get_full_name()}"


class Parent(models.Model):
    """Modèle pour les parents/tuteurs"""
    user_profile = models.OneToOneField(UserProfile, on_delete=models.CASCADE, related_name='parent')
    occupation = models.CharField(max_length=100)
    company = models.CharField(max_length=200, blank=True)
    office_address = models.TextField(blank=True)
    office_phone = models.CharField(max_length=15, blank=True)
    is_primary_contact = models.BooleanField(default=False)
    notification_preference = models.CharField(max_length=20, choices=NOTIFICATION_PREFERENCES, default='email')
    language_preference = models.CharField(max_length=10, default='fr')
    parent_photo = models.ImageField(upload_to='photos/parents/', null=True, blank=True)
    parent_photo_thumbnail = models.ImageField(upload_to='photos/parents/thumbnails/', null=True, blank=True)
    parent_identification = models.ImageField(upload_to='documents/parent_id/', null=True, blank=True)

    class Meta:
        verbose_name = "Parent"
        verbose_name_plural = "Parents"

    def __str__(self):
        return f"{self.user_profile.user.get_full_name()} - Parent"


class ParentStudentRelationship(models.Model):
    """Relation entre parents et étudiants"""
    parent = models.ForeignKey(Parent, on_delete=models.CASCADE, related_name='student_relationships')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='parent_relationships')
    relationship = models.CharField(max_length=20, choices=RELATIONSHIP_TYPES)
    is_primary_contact = models.BooleanField(default=False)
    is_emergency_contact = models.BooleanField(default=False)
    can_pickup = models.BooleanField(default=True)
    authorization_level = models.CharField(max_length=20, choices=AUTHORIZATION_LEVELS, default='standard')

    class Meta:
        verbose_name = "Relation Parent-Étudiant"
        verbose_name_plural = "Relations Parent-Étudiant"
        unique_together = ['parent', 'student']

    def __str__(self):
        return f"{self.parent.user_profile.user.get_full_name()} - {self.student.user_profile.user.get_full_name()}"
