from celery import shared_task
from .bot import NutritionChatbot
from .mcp_analyzers import MCPAnalyzer
from .scorer import RewardModelScorer
from .memory import ConversationMemory, MemoryManager
from .models import Conversation, CategoryScore
import asyncio
from typing import Dict
import logging

logger = logging.getLogger(__name__)


@shared_task
def process_user_message(conversation_id: str, user_message: str) -> Dict:
    """
    Kullanıcı mesajını işleyen asenkron Celery task.
    
    Bu task:
    1. MCP analizi çalıştırır (5 araç paralel)
    2. Bot yanıtı üretir
    3. Gerekirse final puanları hesaplar
    
    Args:
        conversation_id: Konuşma ID'si
        user_message: Kullanıcının mesajı
        
    Returns:
        İşlem sonuç dict'i
    """
    try:
        return asyncio.run(_process_message_async(conversation_id, user_message))
    except Exception as e:
        logger.error(f"Mesaj işleme hatası: {str(e)}", exc_info=True)
        return {
            'error': str(e),
            'bot_response': 'Üzgünüm, bir hata oluştu. Lütfen tekrar deneyin.',
            'is_complete': False,
            'current_turn': 0
        }


async def _process_message_async(conversation_id: str, user_message: str) -> Dict:
    """
    Mesaj işleme mantığının asenkron versiyonu.
    
    Args:
        conversation_id: Konuşma ID'si
        user_message: Kullanıcının mesajı
        
    Returns:
        İşlem sonuç dict'i
    """
    chatbot = NutritionChatbot()
    mcp_analyzer = MCPAnalyzer()
    memory = ConversationMemory(conversation_id)
    
    try:
        conversation = Conversation.objects.get(id=conversation_id)
    except Conversation.DoesNotExist:
        raise ValueError(f"Konuşma bulunamadı: {conversation_id}")
    
    if conversation.status != 'active':
        return {
            'error': 'Bu konuşma zaten tamamlandı',
            'bot_response': 'Bu konuşma sona erdi.',
            'is_complete': True,
            'current_turn': conversation.current_turn
        }
    
    conversation_history = memory.get_history(include_mcp=False)
    
    logger.info(f"MCP analizi başlatılıyor - Konuşma: {conversation_id}")
    mcp_results = await mcp_analyzer.analyze_all_categories(
        user_message,
        conversation_history
    )
    logger.info(f"MCP analizi tamamlandı - Konuşma: {conversation_id}")
    
    memory.add_message('user', user_message, mcp_results)
    
    current_turn = memory.increment_turn()
    
    logger.info(f"Bot yanıtı üretiliyor - Tur: {current_turn}")
    bot_response = await chatbot.respond(
        user_message,
        conversation_history,
        mcp_results,
        current_turn
    )
    logger.info(f"Bot yanıtı üretildi")
    
    memory.add_message('assistant', bot_response)
    
    should_end = chatbot.should_end_conversation(current_turn, mcp_results)
    
    final_scores = None
    if should_end:
        logger.info(f"Konuşma sonlandırılıyor - Final puanlar hesaplanıyor")
        final_scores = await _calculate_final_scores(memory, conversation)
        logger.info(f"Final puanlar hesaplandı: {final_scores.get('total_score', 0)}")
    
    return {
        'bot_response': bot_response,
        'mcp_analysis': mcp_results,
        'is_complete': should_end,
        'current_turn': current_turn,
        'final_scores': final_scores
    }


async def _calculate_final_scores(
    memory: ConversationMemory,
    conversation: Conversation
) -> Dict:
    """
    Final puanları hesaplar ve veritabanına kaydeder.
    
    Args:
        memory: ConversationMemory örneği
        conversation: Conversation objesi
        
    Returns:
        Puanlama sonuçları
    """
    scorer = RewardModelScorer()
    
    conversation_history = memory.get_history(include_mcp=False)
    all_mcp_results = memory.get_all_mcp_results()
    
    final_scores = await scorer.calculate_scores(
        conversation_history,
        all_mcp_results
    )
    
    memory.update_conversation_status(
        status='completed',
        final_score=final_scores.get('total_score', 0)
    )
    
    _save_category_scores(conversation, final_scores)
    
    return final_scores


def _save_category_scores(conversation: Conversation, scores: Dict) -> None:
    """
    Kategori puanlarını veritabanına kaydeder.
    
    Args:
        conversation: Conversation objesi
        scores: Puanlama sonuçları
    """
    category_map = {
        'fruits_vegetables': 'fruits_vegetables',
        'hydration': 'hydration',
        'balanced_meals': 'balanced_meals',
        'processed_foods': 'processed_foods',
        'meal_timing': 'meal_timing'
    }
    
    for key, category in category_map.items():
        if key in scores and isinstance(scores[key], dict):
            score_data = scores[key]
            
            CategoryScore.objects.update_or_create(
                conversation=conversation,
                category=category,
                defaults={
                    'score': score_data.get('score', 0),
                    'evidence': score_data.get('evidence', ''),
                    'confidence': 0.0
                }
            )


@shared_task
def cleanup_old_conversations(days: int = 30) -> int:
    """
    Eski konuşmaları temizleyen periyodik task.
    
    Args:
        days: Kaç gün öncesinin verileri silinecek
        
    Returns:
        Silinen konuşma sayısı
    """
    from django.utils import timezone
    from datetime import timedelta
    
    cutoff_date = timezone.now() - timedelta(days=days)
    
    old_conversations = Conversation.objects.filter(
        created_at__lt=cutoff_date,
        status='completed'
    )
    
    count = old_conversations.count()
    old_conversations.delete()
    
    logger.info(f"{count} eski konuşma temizlendi")
    
    return count


@shared_task
def generate_conversation_stats() -> Dict:
    """
    Konuşma istatistikleri üreten periyodik task.
    
    Returns:
        İstatistik dict'i
    """
    from django.db.models import Avg, Count
    
    stats = {
        'total_conversations': Conversation.objects.count(),
        'active_conversations': Conversation.objects.filter(status='active').count(),
        'completed_conversations': Conversation.objects.filter(status='completed').count(),
        'average_score': Conversation.objects.filter(
            final_score__isnull=False
        ).aggregate(Avg('final_score'))['final_score__avg'] or 0,
        'average_turns': Conversation.objects.aggregate(
            Avg('current_turn')
        )['current_turn__avg'] or 0
    }
    
    logger.info(f"İstatistikler oluşturuldu: {stats}")
    
    return stats

