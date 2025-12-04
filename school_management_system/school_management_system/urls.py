from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render


def home(request):
    """Page d'accueil"""
    return render(request, 'home.html')


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    path('accounts/', include('accounts.urls')),
    path('academic/', include('academic.urls')),
    path('attendance/', include('attendance.urls')),
    path('assessment/', include('assessment.urls')),
    path('timetable/', include('timetable.urls')),
    path('communication/', include('communication.urls')),
    path('library/', include('library.urls')),
    path('events/', include('events.urls')),
    path('staff/', include('staff_management.urls')),
    path('examination/', include('examination.urls')),
    path('parent/', include('parent_portal.urls')),
    path('analytics/', include('analytics.urls')),
    path('finance/', include('finance.urls')),
]

# Servir les fichiers media en développement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
