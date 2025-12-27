from django.contrib import admin
from .models import Conversation, Message, CategoryScore


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ['session_id', 'status', 'current_turn', 'final_score', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['session_id']
    readonly_fields = ['id', 'created_at', 'completed_at']


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['conversation', 'role', 'content_preview', 'created_at']
    list_filter = ['role', 'created_at']
    search_fields = ['content', 'conversation__session_id']
    readonly_fields = ['created_at']
    
    def content_preview(self, obj):
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
    content_preview.short_description = 'İçerik Önizleme'


@admin.register(CategoryScore)
class CategoryScoreAdmin(admin.ModelAdmin):
    list_display = ['conversation', 'category', 'score', 'confidence', 'created_at']
    list_filter = ['category', 'created_at']
    search_fields = ['conversation__session_id', 'evidence']
    readonly_fields = ['created_at']

