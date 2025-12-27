"""
MongoDB modelleri - Mongoengine kullanarak.
PostgreSQL yerine MongoDB ile çalışır.
"""

from mongoengine import (
    Document,
    StringField,
    IntField,
    FloatField,
    DateTimeField,
    DictField,
    ListField,
    UUIDField
)
import uuid
from datetime import datetime


class Conversation(Document):
    """
    Konuşma oturumu model sınıfı.
    Her kullanıcı etkileşimi için bir konuşma kaydı tutulur.
    """
    
    STATUS_CHOICES = ['active', 'completed']
    
    id = UUIDField(primary_key=True, default=uuid.uuid4, binary=False)
    session_id = StringField(required=True, unique=True, max_length=100)
    status = StringField(choices=STATUS_CHOICES, default='active')
    current_turn = IntField(default=0)
    final_score = IntField()
    created_at = DateTimeField(default=datetime.utcnow)
    completed_at = DateTimeField()
    
    meta = {
        'collection': 'conversations',
        'indexes': [
            '-created_at',
            'session_id',
            'status'
        ]
    }
    
    def __str__(self):
        return f"Konuşma {self.session_id} - {self.status}"


class Message(Document):
    """
    Konuşma mesajları model sınıfı.
    Her mesaj bir konuşmaya bağlıdır.
    """
    
    ROLE_CHOICES = ['user', 'assistant']
    
    conversation_id = UUIDField(required=True, binary=False)
    role = StringField(choices=ROLE_CHOICES, required=True)
    content = StringField(required=True)
    mcp_analysis = DictField()
    created_at = DateTimeField(default=datetime.utcnow)
    
    meta = {
        'collection': 'messages',
        'indexes': [
            'conversation_id',
            'created_at',
            ('conversation_id', 'created_at')
        ],
        'ordering': ['created_at']
    }
    
    def __str__(self):
        return f"{self.role}: {self.content[:50]}..."


class CategoryScore(Document):
    """
    Kategori puanları model sınıfı.
    Her konuşma için 5 kategori puanı saklanır.
    """
    
    CATEGORY_CHOICES = [
        'fruits_vegetables',
        'hydration',
        'balanced_meals',
        'processed_foods',
        'meal_timing'
    ]
    
    conversation_id = UUIDField(required=True, binary=False)
    category = StringField(choices=CATEGORY_CHOICES, required=True)
    score = IntField(required=True)
    evidence = StringField(default='')
    confidence = FloatField(default=0.0)
    created_at = DateTimeField(default=datetime.utcnow)
    
    meta = {
        'collection': 'category_scores',
        'indexes': [
            'conversation_id',
            'category',
            ('conversation_id', 'category')
        ]
    }
    
    def __str__(self):
        category_names = {
            'fruits_vegetables': 'Meyve ve Sebzeler',
            'hydration': 'Hidrasyon',
            'balanced_meals': 'Dengeli Öğünler',
            'processed_foods': 'İşlenmiş Gıdalar',
            'meal_timing': 'Öğün Zamanlaması'
        }
        return f"{category_names.get(self.category, self.category)}: {self.score}"

