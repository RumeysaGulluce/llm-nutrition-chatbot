from rest_framework import serializers
from .models import Conversation, Message, CategoryScore


class MessageSerializer(serializers.ModelSerializer):
    """Message model serializer'ı."""
    
    class Meta:
        model = Message
        fields = ['id', 'role', 'content', 'created_at']
        read_only_fields = ['id', 'created_at']


class CategoryScoreSerializer(serializers.ModelSerializer):
    """CategoryScore model serializer'ı."""
    
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    
    class Meta:
        model = CategoryScore
        fields = ['id', 'category', 'category_display', 'score', 'evidence', 'confidence', 'created_at']
        read_only_fields = ['id', 'created_at']


class ConversationSerializer(serializers.ModelSerializer):
    """Conversation model serializer'ı."""
    
    messages = MessageSerializer(many=True, read_only=True)
    scores = CategoryScoreSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Conversation
        fields = [
            'id',
            'session_id',
            'status',
            'status_display',
            'current_turn',
            'final_score',
            'created_at',
            'completed_at',
            'messages',
            'scores'
        ]
        read_only_fields = ['id', 'created_at', 'completed_at']


class ConversationListSerializer(serializers.ModelSerializer):
    """Konuşma listesi için basit serializer."""
    
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    message_count = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Conversation
        fields = [
            'id',
            'session_id',
            'status',
            'status_display',
            'current_turn',
            'final_score',
            'created_at',
            'completed_at',
            'message_count'
        ]
        read_only_fields = ['id', 'created_at', 'completed_at']


class SendMessageSerializer(serializers.Serializer):
    """Mesaj gönderme için serializer."""
    
    message = serializers.CharField(
        required=True,
        max_length=2000,
        allow_blank=False,
        error_messages={
            'required': 'Mesaj gereklidir',
            'blank': 'Mesaj boş olamaz',
            'max_length': 'Mesaj maksimum 2000 karakter olabilir'
        }
    )


class BotResponseSerializer(serializers.Serializer):
    """Bot yanıtı için serializer."""
    
    bot_response = serializers.CharField()
    turn_number = serializers.IntegerField()
    is_complete = serializers.BooleanField()
    mcp_analysis = serializers.DictField(required=False)
    final_scores = serializers.DictField(required=False)


class StartConversationResponseSerializer(serializers.Serializer):
    """Konuşma başlatma yanıtı için serializer."""
    
    conversation_id = serializers.UUIDField()
    session_id = serializers.CharField()
    bot_message = serializers.CharField()


class ScoreBreakdownSerializer(serializers.Serializer):
    """Puan detayları için serializer."""
    
    score = serializers.IntegerField()
    evidence = serializers.CharField(allow_blank=True)
    reasoning = serializers.CharField(required=False, allow_blank=True)


class FinalScoreSerializer(serializers.Serializer):
    """Final puanı için serializer."""
    
    total_score = serializers.IntegerField()
    overall_assessment = serializers.CharField(required=False)
    fruits_vegetables = ScoreBreakdownSerializer()
    hydration = ScoreBreakdownSerializer()
    balanced_meals = ScoreBreakdownSerializer()
    processed_foods = ScoreBreakdownSerializer()
    meal_timing = ScoreBreakdownSerializer()

