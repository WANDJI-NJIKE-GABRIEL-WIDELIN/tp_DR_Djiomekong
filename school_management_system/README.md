# README - École Management System

## Installation

### 1. Créer un environnement virtuel
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# OU
venv\Scripts\activate  # Windows
```

### 2. Installer les dépendances
```bash
pip install -r requirements.txt
```

### 3. Configuration de la base de données
```bash
python manage.py migrate
```

### 4. Créer un superutilisateur
```bash
python manage.py createsuperuser
```

### 5. Lancer le serveur
```bash
python manage.py runserver
```

Accédez à: http://localhost:8000/admin/

## Modules Installés

✅ **Finance** - Gestion des frais et paiements  
✅ **Notifications** - Email/SMS automatiques  
✅ **Admissions** - Demandes d'inscription en ligne  
✅ **Mobile** - Interface responsive et PWA  

## Configuration Email (Optionnel)

Ajoutez dans `settings.py`:
```python
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_HOST_USER = 'votre-email@gmail.com'
EMAIL_HOST_PASSWORD = 'votre-mot-de-passe'
```

## Configuration SMS (Optionnel)

Pour Twilio, ajoutez dans `settings.py`:
```python
TWILIO_ACCOUNT_SID = 'votre_sid'
TWILIO_AUTH_TOKEN = 'votre_token'
TWILIO_FROM_NUMBER = '+1234567890'
```
