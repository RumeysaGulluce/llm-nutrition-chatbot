from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.http import StreamingHttpResponse
from .models_mongodb import Conversation, CategoryScore, Message
from .tasks_mongodb import process_user_message
from .memory_mongodb import MemoryManager, ConversationMemory
from .bot import NutritionChatbot
from .mcp_analyzers import MCPAnalyzer
from .serializers import (
    SendMessageSerializer,
    StartConversationResponseSerializer,
)
import uuid
import logging
import asyncio
import json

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
        conversation = Conversation.objects(id=conversation_id).first()
        if not conversation:
            return Response(
                {'error': 'Konuşma bulunamadı'},
                status=status.HTTP_404_NOT_FOUND
            )
    except Exception:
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
        
        logger.info(f"Mesaj işlendi - Tur: {task_result['current_turn']}")
        
        return Response(response_data, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"Mesaj işleme hatası: {str(e)}", exc_info=True)
        return Response(
            {'error': 'Mesaj işlenirken hata oluştu'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def send_message_stream(request, conversation_id):
    """
    Konuşmaya mesaj gönderir ve STREAMING yanıt döner (token by token).
    
    POST /api/v1/conversations/{id}/messages/stream
    
    Args:
        conversation_id: Konuşma UUID'si
        
    Body:
        {"message": "Kullanıcı mesajı"}
    
    Returns:
        Server-Sent Events (SSE) stream
    """
    serializer = SendMessageSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
    
    user_message = serializer.validated_data['message']
    
    try:
        conversation = Conversation.objects(id=conversation_id).first()
        if not conversation:
            return Response(
                {'error': 'Konuşma bulunamadı'},
                status=status.HTTP_404_NOT_FOUND
            )
    except Exception:
        return Response(
            {'error': 'Konuşma bulunamadı'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    if conversation.status != 'active':
        return Response(
            {'error': 'Bu konuşma tamamlanmış'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Streaming response döndür
    def event_stream():
        """SSE formatında streaming response generator."""
        try:
            # Async işlemi sync context'te çalıştır
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                # Async generator'ı consume et
                async_gen = _process_message_stream(conversation_id, user_message)
                
                while True:
                    try:
                        # Her chunk'ı async olarak al
                        chunk = loop.run_until_complete(async_gen.__anext__())
                        yield f"data: {json.dumps(chunk)}\n\n"
                    except StopAsyncIteration:
                        # Generator bitti
                        break
            finally:
                loop.close()
                
        except Exception as e:
            logger.error(f"Streaming hatası: {str(e)}", exc_info=True)
            yield f"data: {json.dumps({'error': str(e), 'done': True})}\n\n"
    
    response = StreamingHttpResponse(
        event_stream(),
        content_type='text/event-stream'
    )
    response['Cache-Control'] = 'no-cache'
    response['X-Accel-Buffering'] = 'no'
    return response


async def _process_message_stream(conversation_id: str, user_message: str):
    """
    Streaming mesaj işleme (internal async helper).
    
    Yields:
        Dict chunks: {'token': '...', 'done': False} veya son mesajda {'done': True, ...}
    """
    chatbot = NutritionChatbot()
    mcp_analyzer = MCPAnalyzer()
    memory = ConversationMemory(conversation_id)
    
    try:
        async with chatbot.client:
            async with mcp_analyzer.client:
                conversation = Conversation.objects(id=conversation_id).first()
                
                # **KRİTİK FİX: User mesajını ÖNCE ekle ki MCP görebilsin!**
                # Eski history al
                conversation_history = memory.get_history(include_mcp=False)
                
                # User mesajını ekle (DB'ye kaydetmeden, sadece analiz için)
                conversation_history_for_mcp = conversation_history + [
                    {"role": "user", "content": user_message}
                ]
                
                # 1. MCP analizi (arka planda)
                logger.info(f"MCP analizi başlatılıyor - Konuşma: {conversation_id}")
                logger.info(f"User message: {user_message}")
                logger.info(f"History length: {len(conversation_history_for_mcp)} messages")
                
                mcp_results = await mcp_analyzer.analyze_all_categories(
                    user_message,
                    conversation_history_for_mcp  # ← Current mesajla birlikte!
                )
                
                # [DEBUG] MCP DEBUG - Her kategori için detaylı log
                logger.info(f"=" * 80)
                logger.info(f"MCP ANALYSIS RESULTS - Turn {conversation.current_turn + 1}")
                logger.info(f"=" * 80)
                for category, result in mcp_results.items():
                    if isinstance(result, dict):
                        logger.info(f"[MCP] {category.upper()}")
                        logger.info(f"   [+] Detected: {result.get('detected', False)}")
                        logger.info(f"   [+] Confidence: {result.get('confidence', 0.0):.2f}")
                        logger.info(f"   [+] Depth: {result.get('depth', 'none')}")
                        logger.info(f"   [+] Evidence: {result.get('evidence', 'N/A')[:100]}")
                        if result.get('negative_context'):
                            logger.warning(f"   [!]  NEGATIVE CONTEXT DETECTED!")
                logger.info(f"=" * 80)
                
                memory.add_message('user', user_message, mcp_results)
                current_turn = memory.increment_turn()
                
                # 2. Bot yanıtı - STREAMING
                logger.info(f"Bot yanıtı streaming başlıyor - Tur: {current_turn}")
                
                full_response = ""
                async for token in chatbot.respond_stream(
                    user_message,
                    conversation_history_for_mcp,  # ← Current mesajla birlikte!
                    mcp_results,
                    current_turn
                ):
                    full_response += token
                    yield {
                        'token': token,
                        'done': False
                    }
                
                # Tam yanıtı kaydet
                memory.add_message('assistant', full_response)
                
                # 3. Konuşma bitmiş mi kontrol et - TÜM MCP sonuçlarına bak
                all_mcp_results = memory.get_all_mcp_results()
                should_end = chatbot.should_end_conversation(current_turn, all_mcp_results)
                
                # 4. Final chunk - metadata ile
                final_chunk = {
                    'done': True,
                    'turn_number': current_turn,
                    'is_complete': should_end,
                    'mcp_analysis': mcp_results
                }
                
                # Eğer konuşma bittiyse skorları hesapla
                if should_end:
                    from .tasks_mongodb import _calculate_final_scores
                    logger.info(f"Konuşma sonlandırılıyor - Final puanlar hesaplanıyor")
                    final_scores = await _calculate_final_scores(memory, conversation)
                    final_chunk['final_scores'] = final_scores
                    logger.info(f"Final puanlar hesaplandı: {final_scores.get('total_score', 0)}")
                
                yield final_chunk
                
    except Exception as e:
        logger.error(f"Stream processing error: {str(e)}", exc_info=True)
        yield {
            'error': str(e),
            'done': True
        }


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
        conversation = Conversation.objects(id=conversation_id).first()
        if not conversation:
            return Response(
                {'error': 'Konuşma bulunamadı'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        messages = Message.objects(conversation_id=conversation_id).order_by('created_at')
        scores = CategoryScore.objects(conversation_id=conversation_id)
        
        response_data = {
            'id': str(conversation.id),
            'session_id': conversation.session_id,
            'status': conversation.status,
            'current_turn': conversation.current_turn,
            'final_score': conversation.final_score,
            'created_at': conversation.created_at.isoformat() if conversation.created_at else None,
            'completed_at': conversation.completed_at.isoformat() if conversation.completed_at else None,
            'messages': [
                {
                    'role': msg.role,
                    'content': msg.content,
                    'created_at': msg.created_at.isoformat() if msg.created_at else None
                }
                for msg in messages
            ],
            'scores': [
                {
                    'category': score.category,
                    'score': score.score,
                    'evidence': score.evidence,
                    'confidence': score.confidence
                }
                for score in scores
            ]
        }
        
        return Response(response_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Konuşma getirme hatası: {str(e)}", exc_info=True)
        return Response(
            {'error': 'Konuşma getirilemedi'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def list_conversations(request):
    """
    Tüm konuşmaları listeler.
    
    GET /api/v1/conversations/list
    
    Query Parameters:
        status: Duruma göre filtrele (active/completed)
        limit: Maksimum sonuç sayısı (varsayılan: 50)
    
    Returns:
        200: Konuşma listesi
    """
    try:
        queryset = Conversation.objects.all().order_by('-created_at')
        
        status_filter = request.query_params.get('status')
        if status_filter in ['active', 'completed']:
            queryset = queryset.filter(status=status_filter)
        
        limit = int(request.query_params.get('limit', 50))
        queryset = queryset[:limit]
        
        response_data = [
            {
                'id': str(conv.id),
                'session_id': conv.session_id,
                'status': conv.status,
                'current_turn': conv.current_turn,
                'final_score': conv.final_score,
                'created_at': conv.created_at.isoformat() if conv.created_at else None,
                'completed_at': conv.completed_at.isoformat() if conv.completed_at else None,
                'message_count': Message.objects(conversation_id=conv.id).count()
            }
            for conv in queryset
        ]
        
        return Response(response_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Konuşma listeleme hatası: {str(e)}", exc_info=True)
        return Response(
            {'error': 'Konuşmalar listelenemedi'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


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
        conversation = Conversation.objects(id=conversation_id).first()
        if not conversation:
            return Response(
                {'error': 'Konuşma bulunamadı'},
                status=status.HTTP_404_NOT_FOUND
            )
    except Exception:
        return Response(
            {'error': 'Konuşma bulunamadı'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    if conversation.status != 'completed':
        return Response(
            {'error': 'Konuşma henüz tamamlanmadı'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        scores = CategoryScore.objects(conversation_id=conversation_id)
        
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
        
    except Exception as e:
        logger.error(f"Puan getirme hatası: {str(e)}", exc_info=True)
        return Response(
            {'error': 'Puanlar getirilemedi'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['DELETE'])
def delete_conversation(request, conversation_id):
    """
    Konuşmayı siler.
    
    DELETE /api/v1/conversations/{id}/delete
    
    Args:
        conversation_id: Konuşma UUID'si
    
    Returns:
        204: Başarıyla silindi
        404: Konuşma bulunamadı
    """
    try:
        conversation = Conversation.objects(id=conversation_id).first()
        if not conversation:
            return Response(
                {'error': 'Konuşma bulunamadı'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # İlişkili tüm verileri sil
        Message.objects(conversation_id=conversation_id).delete()
        CategoryScore.objects(conversation_id=conversation_id).delete()
        conversation.delete()
        
        logger.info(f"Konuşma silindi: {conversation_id}")
        
        return Response(status=status.HTTP_204_NO_CONTENT)
        
    except Exception as e:
        logger.error(f"Konuşma silme hatası: {str(e)}", exc_info=True)
        return Response(
            {'error': 'Konuşma silinemedi'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def health_check(request):
    """
    Servis sağlık kontrolü.
    
    GET /api/v1/health
    
    Returns:
        200: Servis çalışıyor
    """
    try:
        # MongoDB bağlantısını kontrol et
        Conversation.objects.first()
        db_status = 'healthy'
    except Exception:
        db_status = 'unhealthy'
    
    return Response({
        'status': 'healthy',
        'database': db_status,
        'database_type': 'MongoDB',
        'version': '2.0.0'
    }, status=status.HTTP_200_OK)

