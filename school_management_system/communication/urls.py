from django.urls import path
from . import views

app_name = 'communication'

urlpatterns = [
    # Notices
    path('notices/', views.notice_list, name='notice_list'),
    path('notices/create/', views.create_notice, name='create_notice'),
    path('notices/<int:notice_id>/', views.notice_detail, name='notice_detail'),
    
    # Messaging
    path('inbox/', views.inbox, name='inbox'),
    path('sent/', views.sent_messages, name='sent_messages'),
    path('compose/', views.compose_message, name='compose_message'),
    path('message/<int:message_id>/', views.message_detail, name='message_detail'),
]

