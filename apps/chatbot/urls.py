from django.urls import path
from . import views_mongodb as views

urlpatterns = [
    path('health', views.health_check, name='health-check'),
    
    path('conversations', views.start_conversation, name='start-conversation'),
    path('conversations/list', views.list_conversations, name='list-conversations'),
    path('conversations/<uuid:conversation_id>', views.get_conversation, name='get-conversation'),
    path('conversations/<uuid:conversation_id>/messages', views.send_message, name='send-message'),
    path('conversations/<uuid:conversation_id>/messages/stream', views.send_message_stream, name='send-message-stream'),  # STREAMING!
    path('conversations/<uuid:conversation_id>/score', views.get_score, name='get-score'),
    path('conversations/<uuid:conversation_id>/delete', views.delete_conversation, name='delete-conversation'),
]
