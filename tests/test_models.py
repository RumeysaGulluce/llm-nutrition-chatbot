import pytest
from django.test import TestCase
from apps.chatbot.models import Conversation, Message, CategoryScore
import uuid


class TestModels(TestCase):
    """Model testleri."""
    
    def setUp(self):
        """Test verilerini hazırlar."""
        self.conversation = Conversation.objects.create(
            session_id=str(uuid.uuid4()),
            status='active'
        )
    
    def test_conversation_creation(self):
        """Konuşma oluşturulur."""
        assert self.conversation.id is not None
        assert self.conversation.status == 'active'
        assert self.conversation.current_turn == 0
    
    def test_message_creation(self):
        """Mesaj oluşturulur."""
        message = Message.objects.create(
            conversation=self.conversation,
            role='user',
            content='Test mesajı'
        )
        
        assert message.id is not None
        assert message.role == 'user'
        assert message.content == 'Test mesajı'
        assert message.conversation == self.conversation
    
    def test_category_score_creation(self):
        """Kategori puanı oluşturulur."""
        score = CategoryScore.objects.create(
            conversation=self.conversation,
            category='fruits_vegetables',
            score=75,
            evidence='Test kanıt',
            confidence=0.8
        )
        
        assert score.id is not None
        assert score.category == 'fruits_vegetables'
        assert score.score == 75
        assert score.confidence == 0.8
    
    def test_conversation_messages_relation(self):
        """Konuşma-mesaj ilişkisi çalışır."""
        Message.objects.create(
            conversation=self.conversation,
            role='user',
            content='Mesaj 1'
        )
        Message.objects.create(
            conversation=self.conversation,
            role='assistant',
            content='Mesaj 2'
        )
        
        messages = self.conversation.messages.all()
        assert messages.count() == 2
    
    def test_conversation_scores_relation(self):
        """Konuşma-puan ilişkisi çalışır."""
        CategoryScore.objects.create(
            conversation=self.conversation,
            category='hydration',
            score=80
        )
        CategoryScore.objects.create(
            conversation=self.conversation,
            category='balanced_meals',
            score=65
        )
        
        scores = self.conversation.scores.all()
        assert scores.count() == 2
    
    def test_unique_category_per_conversation(self):
        """Aynı konuşmada kategori tekrarlanamaz."""
        CategoryScore.objects.create(
            conversation=self.conversation,
            category='fruits_vegetables',
            score=70
        )
        
        with pytest.raises(Exception):
            CategoryScore.objects.create(
                conversation=self.conversation,
                category='fruits_vegetables',
                score=80
            )

