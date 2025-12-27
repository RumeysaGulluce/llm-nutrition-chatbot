import redis
import json
import os
from typing import Dict, List, Optional
from .models_mongodb import Conversation, Message


class ConversationMemory:
    """
    Hibrit bellek yönetimi sınıfı.
    Redis: Hızlı önbellek (cache)
    MongoDB: Kalıcı veri saklama
    """
    
    def __init__(self, conversation_id: str):
        """
        Memory Manager'ı başlatır.
        
        Args:
            conversation_id: Konuşma ID'si
        """
        self.conversation_id = conversation_id
        self.redis_key = f"conv:{conversation_id}"
        
        redis_url = os.getenv('REDIS_URL', 'redis://redis:6379/0')
        self.redis_client = redis.from_url(redis_url, decode_responses=True)
        
        self.cache_ttl = 86400
    
    def add_message(
        self,
        role: str,
        content: str,
        mcp_analysis: Optional[Dict] = None
    ) -> Message:
        """
        Konuşmaya yeni mesaj ekler (hem Redis hem MongoDB).
        
        Args:
            role: Mesaj rolü ('user' veya 'assistant')
            content: Mesaj içeriği
            mcp_analysis: MCP analiz sonuçları (opsiyonel)
            
        Returns:
            Oluşturulan Message objesi
        """
        try:
            conversation = Conversation.objects(id=self.conversation_id).first()
            if not conversation:
                raise ValueError(f"Konuşma bulunamadı: {self.conversation_id}")
        except Exception as e:
            raise ValueError(f"Konuşma bulunamadı: {self.conversation_id}")
        
        message = Message(
            conversation_id=self.conversation_id,
            role=role,
            content=content,
            mcp_analysis=mcp_analysis
        )
        message.save()
        
        self._invalidate_cache()
        
        return message
    
    def get_history(self, include_mcp: bool = False) -> List[Dict[str, str]]:
        """
        Konuşma geçmişini döndürür (önce Redis, yoksa MongoDB).
        
        Args:
            include_mcp: MCP analiz sonuçlarını dahil etmeli mi
            
        Returns:
            Konuşma geçmişi listesi
        """
        cache_key = f"{self.redis_key}:{'with_mcp' if include_mcp else 'without_mcp'}"
        
        try:
            cached = self.redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
        except Exception:
            pass
        
        history = self._load_from_db(include_mcp)
        
        try:
            self.redis_client.setex(
                cache_key,
                self.cache_ttl,
                json.dumps(history, ensure_ascii=False)
            )
        except Exception:
            pass
        
        return history
    
    def get_all_mcp_results(self) -> List[Dict]:
        """
        Tüm turlardan MCP analiz sonuçlarını döndürür.
        
        Returns:
            MCP analiz sonuçları listesi
        """
        try:
            messages = Message.objects(
                conversation_id=self.conversation_id,
                role='user',
                mcp_analysis__ne=None
            ).order_by('created_at')
            
            return [msg.mcp_analysis for msg in messages if msg.mcp_analysis]
        except Exception:
            return []
    
    def update_conversation_status(
        self,
        status: str,
        final_score: Optional[int] = None
    ) -> None:
        """
        Konuşma durumunu günceller.
        
        Args:
            status: Yeni durum ('active' veya 'completed')
            final_score: Final puanı (opsiyonel)
        """
        try:
            conversation = Conversation.objects(id=self.conversation_id).first()
            if not conversation:
                raise ValueError(f"Konuşma bulunamadı: {self.conversation_id}")
            
            conversation.status = status
            
            if final_score is not None:
                conversation.final_score = final_score
            
            if status == 'completed':
                from datetime import datetime
                conversation.completed_at = datetime.utcnow()
            
            conversation.save()
            
            self._invalidate_cache()
        except Exception as e:
            raise ValueError(f"Konuşma güncellenemedi: {str(e)}")
    
    def increment_turn(self) -> int:
        """
        Konuşma turunu artırır.
        
        Returns:
            Yeni tur sayısı
        """
        try:
            conversation = Conversation.objects(id=self.conversation_id).first()
            if not conversation:
                raise ValueError(f"Konuşma bulunamadı: {self.conversation_id}")
            
            conversation.current_turn += 1
            conversation.save()
            return conversation.current_turn
        except Exception as e:
            raise ValueError(f"Tur artırılamadı: {str(e)}")
    
    def get_current_turn(self) -> int:
        """
        Mevcut tur sayısını döndürür.
        
        Returns:
            Mevcut tur sayısı
        """
        try:
            conversation = Conversation.objects(id=self.conversation_id).first()
            if conversation:
                return conversation.current_turn
            return 0
        except Exception:
            return 0
    
    def _load_from_db(self, include_mcp: bool = False) -> List[Dict[str, str]]:
        """
        MongoDB'den konuşma geçmişini yükler.
        
        Args:
            include_mcp: MCP analiz sonuçlarını dahil etmeli mi
            
        Returns:
            Konuşma geçmişi listesi
        """
        try:
            messages = Message.objects(
                conversation_id=self.conversation_id
            ).order_by('created_at')
            
            history = []
            for msg in messages:
                item = {
                    "role": msg.role,
                    "content": msg.content
                }
                
                if include_mcp and msg.mcp_analysis:
                    item["mcp_analysis"] = msg.mcp_analysis
                
                history.append(item)
            
            return history
        except Exception:
            return []
    
    def _invalidate_cache(self) -> None:
        """Redis cache'ini temizler."""
        try:
            pattern = f"{self.redis_key}:*"
            keys = self.redis_client.keys(pattern)
            if keys:
                self.redis_client.delete(*keys)
        except Exception:
            pass
    
    def clear_all(self) -> None:
        """
        Konuşma için tüm verileri temizler.
        DİKKAT: Bu işlem geri alınamaz!
        """
        try:
            self._invalidate_cache()
            Message.objects(conversation_id=self.conversation_id).delete()
        except Exception:
            pass


class MemoryManager:
    """
    Konuşma bellekleri için factory sınıfı.
    """
    
    @staticmethod
    def get_memory(conversation_id: str) -> ConversationMemory:
        """
        Konuşma ID'si için ConversationMemory örneği döndürür.
        
        Args:
            conversation_id: Konuşma ID'si
            
        Returns:
            ConversationMemory örneği
        """
        return ConversationMemory(conversation_id)
    
    @staticmethod
    def create_conversation(session_id: str) -> Conversation:
        """
        Yeni konuşma oluşturur.
        
        Args:
            session_id: Oturum ID'si
            
        Returns:
            Oluşturulan Conversation objesi
        """
        conversation = Conversation(
            session_id=session_id,
            status='active',
            current_turn=0
        )
        conversation.save()
        return conversation

