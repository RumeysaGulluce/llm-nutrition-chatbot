from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Count
from .models import Conversation, CategoryScore
from .tasks import process_user_message
from .memory import MemoryManager, ConversationMemory
from .bot import NutritionChatbot
from .serializers import (
    ConversationSerializer,
    ConversationListSerializer,
    SendMessageSerializer,
    BotResponseSerializer,
    StartConversationResponseSerializer,
    FinalScoreSerializer
)
import uuid
import logging

logger = logging.getLogger(__name__)


@api_view(['POST'])
def start_conversation(request):
    """
    Yeni konuşma başlatır.
    
    POST /api/v1/conversations
    
    Returns:
        201: Konuşma başarıyla oluşturuldu
        500: Sunucu hatası
    """
    try:
        session_id = str(uuid.uuid4())
        conversation = MemoryManager.create_conversation(session_id)
        
        chatbot = NutritionChatbot()
        initial_message = chatbot.get_initial_message()
        
        memory = MemoryManager.get_memory(str(conversation.id))
        memory.add_message('assistant', initial_message)
        
        response_data = {
            'conversation_id': str(conversation.id),
            'session_id': conversation.session_id,
            'bot_message': initial_message
        }
        
        serializer = StartConversationResponseSerializer(response_data)
        
        logger.info(f"Yeni konuşma oluşturuldu: {conversation.id}")
        
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    except Exception as e:
        logger.error(f"Konuşma başlatma hatası: {str(e)}", exc_info=True)
        return Response(
            {'error': 'Konuşma başlatılamadı'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def send_message(request, conversation_id):
    """
    Konuşmaya mesaj gönderir.
    
    POST /api/v1/conversations/{id}/messages
    
    Args:
        conversation_id: Konuşma UUID'si
        
    Body:
        {"message": "Kullanıcı mesajı"}
    
    Returns:
        200: Mesaj başarıyla işlendi
        400: Geçersiz istek
        404: Konuşma bulunamadı
        500: Sunucu hatası
    """
    serializer = SendMessageSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
    
    user_message = serializer.validated_data['message']
    
    try:
        conversation = Conversation.objects.get(id=conversation_id)
    except Conversation.DoesNotExist:
        return Response(
            {'error': 'Konuşma bulunamadı'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    if conversation.status != 'active':
        return Response(
            {'error': 'Bu konuşma tamamlanmış'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        logger.info(f"Mesaj işleniyor - Konuşma: {conversation_id}")
        
        task_result = process_user_message(conversation_id, user_message)
        
        if 'error' in task_result:
            return Response(
                {'error': task_result['error']},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        response_data = {
            'bot_response': task_result['bot_response'],
            'turn_number': task_result['current_turn'],
            'is_complete': task_result['is_complete'],
            'mcp_analysis': task_result.get('mcp_analysis'),
            'final_scores': task_result.get('final_scores')
        }
        
        response_serializer = BotResponseSerializer(response_data)
        
        logger.info(f"Mesaj işlendi - Tur: {task_result['current_turn']}")
        
        return Response(response_serializer.data, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"Mesaj işleme hatası: {str(e)}", exc_info=True)
        return Response(
            {'error': 'Mesaj işlenirken hata oluştu'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def get_conversation(request, conversation_id):
    """
    Konuşma detaylarını getirir.
    
    GET /api/v1/conversations/{id}
    
    Args:
        conversation_id: Konuşma UUID'si
    
    Returns:
        200: Konuşma detayları
        404: Konuşma bulunamadı
    """
    try:
        conversation = Conversation.objects.prefetch_related(
            'messages',
            'scores'
        ).get(id=conversation_id)
    except Conversation.DoesNotExist:
        return Response(
            {'error': 'Konuşma bulunamadı'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    serializer = ConversationSerializer(conversation)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def list_conversations(request):
    """
    Tüm konuşmaları listeler.
    
    GET /api/v1/conversations
    
    Query Parameters:
        status: Duruma göre filtrele (active/completed)
        limit: Maksimum sonuç sayısı (varsayılan: 50)
    
    Returns:
        200: Konuşma listesi
    """
    queryset = Conversation.objects.annotate(
        message_count=Count('messages')
    ).order_by('-created_at')
    
    status_filter = request.query_params.get('status')
    if status_filter in ['active', 'completed']:
        queryset = queryset.filter(status=status_filter)
    
    limit = int(request.query_params.get('limit', 50))
    queryset = queryset[:limit]
    
    serializer = ConversationListSerializer(queryset, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def get_score(request, conversation_id):
    """
    Konuşma puanını getirir.
    
    GET /api/v1/conversations/{id}/score
    
    Args:
        conversation_id: Konuşma UUID'si
    
    Returns:
        200: Puan detayları
        400: Konuşma henüz tamamlanmadı
        404: Konuşma bulunamadı
    """
    try:
        conversation = Conversation.objects.get(id=conversation_id)
    except Conversation.DoesNotExist:
        return Response(
            {'error': 'Konuşma bulunamadı'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    if conversation.status != 'completed':
        return Response(
            {'error': 'Konuşma henüz tamamlanmadı'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    scores = CategoryScore.objects.filter(conversation=conversation)
    
    category_map = {
        'fruits_vegetables': 'Meyve ve Sebzeler',
        'hydration': 'Hidrasyon',
        'balanced_meals': 'Dengeli Öğünler',
        'processed_foods': 'İşlenmiş Gıdalar',
        'meal_timing': 'Öğün Zamanlaması'
    }
    
    score_data = {
        'total_score': conversation.final_score or 0,
        'overall_assessment': ''
    }
    
    for score in scores:
        score_data[score.category] = {
            'score': score.score,
            'evidence': score.evidence,
            'category_name': category_map.get(score.category, score.category)
        }
    
    for category in category_map.keys():
        if category not in score_data:
            score_data[category] = {
                'score': 0,
                'evidence': '',
                'category_name': category_map[category]
            }
    
    return Response(score_data, status=status.HTTP_200_OK)


@api_view(['DELETE'])
def delete_conversation(request, conversation_id):
    """
    Konuşmayı siler.
    
    DELETE /api/v1/conversations/{id}
    
    Args:
        conversation_id: Konuşma UUID'si
    
    Returns:
        204: Başarıyla silindi
        404: Konuşma bulunamadı
    """
    try:
        conversation = Conversation.objects.get(id=conversation_id)
        conversation.delete()
        
        logger.info(f"Konuşma silindi: {conversation_id}")
        
        return Response(status=status.HTTP_204_NO_CONTENT)
    except Conversation.DoesNotExist:
        return Response(
            {'error': 'Konuşma bulunamadı'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
def health_check(request):
    """
    Servis sağlık kontrolü.
    
    GET /api/v1/health
    
    Returns:
        200: Servis çalışıyor
    """
    from django.db import connection
    
    try:
        connection.ensure_connection()
        db_status = 'healthy'
    except Exception:
        db_status = 'unhealthy'
    
    return Response({
        'status': 'healthy',
        'database': db_status,
        'version': '1.0.0'
    }, status=status.HTTP_200_OK)

