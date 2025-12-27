from celery import shared_task
from .bot import NutritionChatbot
from .mcp_analyzers import MCPAnalyzer
from .scorer import RewardModelScorer
from .memory_mongodb import ConversationMemory, MemoryManager
from .models_mongodb import Conversation, CategoryScore
import asyncio
from typing import Dict
import logging
from datetime import datetime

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
        # Context manager kullanarak client'ları yönet
        async with chatbot.client:
            async with mcp_analyzer.client:
                try:
                    conversation = Conversation.objects(id=conversation_id).first()
                    if not conversation:
                        raise ValueError(f"Konuşma bulunamadı: {conversation_id}")
                except Exception as e:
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
                logger.info(f"User message: {user_message}")
                
                mcp_results = await mcp_analyzer.analyze_all_categories(
                    user_message,
                    conversation_history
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
                
                logger.info(f"Bot yanıtı üretiliyor - Tur: {current_turn}")
                bot_response = await chatbot.respond(
                    user_message,
                    conversation_history,
                    mcp_results,
                    current_turn
                )
                logger.info(f"Bot yanıtı üretildi")
                
                memory.add_message('assistant', bot_response)
                
                # TÜM turnlardaki MCP sonuçlarını al
                all_mcp_results = memory.get_all_mcp_results()
                should_end = chatbot.should_end_conversation(current_turn, all_mcp_results)
                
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
    except Exception as e:
        # Hata durumunda client'ları güvenli kapat
        try:
            await chatbot.client.close()
        except:
            pass
        try:
            await mcp_analyzer.client.close()
        except:
            pass
        raise


async def _calculate_final_scores(
    memory: ConversationMemory,
    conversation: Conversation
) -> Dict:
    """
    Final puanları hesaplar ve MongoDB'ye kaydeder.
    
    Args:
        memory: ConversationMemory örneği
        conversation: Conversation objesi
        
    Returns:
        Puanlama sonuçları
    """
    scorer = RewardModelScorer()
    
    # Context manager kullanarak scorer client'ı yönet
    async with scorer.client:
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
    Kategori puanlarını MongoDB'ye kaydeder.
    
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
            
            # Önce mevcut kaydı sil
            CategoryScore.objects(
                conversation_id=conversation.id,
                category=category
            ).delete()
            
            # Yeni kayıt oluştur
            CategoryScore(
                conversation_id=conversation.id,
                category=category,
                score=score_data.get('score', 0),
                evidence=score_data.get('evidence', ''),
                confidence=0.0
            ).save()


@shared_task
def cleanup_old_conversations(days: int = 30) -> int:
    """
    Eski konuşmaları temizleyen periyodik task.
    
    Args:
        days: Kaç gün öncesinin verileri silinecek
        
    Returns:
        Silinen konuşma sayısı
    """
    from datetime import timedelta
    
    cutoff_date = datetime.utcnow() - timedelta(days=days)
    
    old_conversations = Conversation.objects(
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
    from mongoengine.queryset.visitor import Q
    
    total = Conversation.objects().count()
    active = Conversation.objects(status='active').count()
    completed = Conversation.objects(status='completed').count()
    
    # Ortalama puan
    completed_convs = Conversation.objects(
        status='completed',
        final_score__ne=None
    )
    
    if completed_convs.count() > 0:
        avg_score = sum([c.final_score for c in completed_convs]) / completed_convs.count()
    else:
        avg_score = 0
    
    # Ortalama tur
    all_convs = Conversation.objects()
    if all_convs.count() > 0:
        avg_turns = sum([c.current_turn for c in all_convs]) / all_convs.count()
    else:
        avg_turns = 0
    
    stats = {
        'total_conversations': total,
        'active_conversations': active,
        'completed_conversations': completed,
        'average_score': round(avg_score, 2),
        'average_turns': round(avg_turns, 2)
    }
    
    logger.info(f"İstatistikler oluşturuldu: {stats}")
    
    return stats

