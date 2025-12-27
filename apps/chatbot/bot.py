from openai import AsyncOpenAI
import os
from typing import Dict, List, AsyncGenerator
from .prompts import ChatbotPrompts


class NutritionChatbot:
    """
    Beslenme konusunda doğal sohbet yapan AI chatbot.
    MCP analiz sonuçlarını kullanarak takip soruları yönlendirir.
    Kullanıcı puanlandığını asla bilmez.
    """
    
    def __init__(self):
        """Chatbot'u başlatır."""
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable bulunamadı")
        
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = "gpt-4o"
        self.max_turns = 7
    
    async def respond(
        self,
        user_message: str,
        conversation_history: List[Dict[str, str]],
        mcp_analysis: Dict,
        current_turn: int
    ) -> str:
        """
        Kullanıcı mesajına doğal yanıt üretir.
        
        Args:
            user_message: Kullanıcının mesajı
            conversation_history: Konuşma geçmişi
            mcp_analysis: MCP analiz sonuçları
            current_turn: Mevcut tur sayısı
            
        Returns:
            Chatbot'un yanıtı
        """
        system_prompt = self._build_system_prompt(mcp_analysis, current_turn)
        
        messages = [
            {"role": "system", "content": system_prompt},
            *conversation_history,
            {"role": "user", "content": user_message}
        ]
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=150
            )
            
            return response.choices[0].message.content
        except Exception as e:
            return f"Üzgünüm, bir hata oluştu: {str(e)}"
    
    async def respond_stream(
        self,
        user_message: str,
        conversation_history: List[Dict[str, str]],
        mcp_analysis: Dict,
        current_turn: int
    ) -> AsyncGenerator[str, None]:
        """
        Kullanıcı mesajına streaming yanıt üretir (token by token).
        
        Args:
            user_message: Kullanıcının mesajı
            conversation_history: Konuşma geçmişi
            mcp_analysis: MCP analiz sonuçları
            current_turn: Mevcut tur sayısı
            
        Yields:
            Her bir token/kelime parçası
        """
        system_prompt = self._build_system_prompt(mcp_analysis, current_turn)
        
        messages = [
            {"role": "system", "content": system_prompt},
            *conversation_history,
            {"role": "user", "content": user_message}
        ]
        
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=150,
                stream=True  # Streaming aktif!
            )
            
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            yield f"Üzgünüm, bir hata oluştu: {str(e)}"
    
    def _build_system_prompt(self, mcp_analysis: Dict, current_turn: int) -> str:
        """
        MCP analizine göre dinamik sistem prompt'u oluşturur.
        
        Args:
            mcp_analysis: MCP analiz sonuçları
            current_turn: Mevcut tur sayısı
            
        Returns:
            Sistem prompt'u
        """
        covered = self._get_covered_categories(mcp_analysis)
        uncovered = self._get_uncovered_categories(mcp_analysis)
        
        covered_text = ', '.join(covered) if covered else 'henüz hiçbiri'
        uncovered_text = ', '.join(uncovered) if uncovered else 'hepsi kapsandı!'
        
        return ChatbotPrompts.get_system_prompt(
            covered_text,
            uncovered_text,
            current_turn,
            self.max_turns
        )
    
    def _get_covered_categories(self, mcp_analysis: Dict) -> List[str]:
        """
        Kapsanan kategorileri döndürür.
        
        Args:
            mcp_analysis: MCP analiz sonuçları
            
        Returns:
            Kapsanan kategori isimleri
        """
        category_names = {
            'fruits_vegetables': 'Meyve/Sebze',
            'hydration': 'Hidrasyon',
            'balanced_meals': 'Dengeli Öğünler',
            'processed_foods': 'İşlenmiş Gıdalar',
            'meal_timing': 'Öğün Zamanlaması'
        }
        
        covered = []
        for key, name in category_names.items():
            if key in mcp_analysis and mcp_analysis[key].get('detected'):
                covered.append(name)
        
        return covered
    
    def _get_uncovered_categories(self, mcp_analysis: Dict) -> List[str]:
        """
        Kapsamadığı kategorileri döndürür.
        
        Args:
            mcp_analysis: MCP analiz sonuçları
            
        Returns:
            Kapsamadığı kategori isimleri
        """
        category_names = {
            'fruits_vegetables': 'Meyve/Sebze',
            'hydration': 'Hidrasyon',
            'balanced_meals': 'Dengeli Öğünler',
            'processed_foods': 'İşlenmiş Gıdalar',
            'meal_timing': 'Öğün Zamanlaması'
        }
        
        uncovered = []
        for key, name in category_names.items():
            if key not in mcp_analysis or not mcp_analysis[key].get('detected'):
                uncovered.append(name)
        
        return uncovered
    
    def should_end_conversation(
        self,
        current_turn: int,
        all_mcp_results: List[Dict]  # TÜM turnlardaki MCP sonuçları
    ) -> bool:
        """
        Sohbetin bitip bitmemesi gerektiğine karar verir.
        
        MANTIK:
        - Max turn'e ulaştıysa bitir
        - 5 kategorinin hepsi en az 1 kez tespit edildiyse VE çoğu moderate/deep ise bitir
        - Değilse devam et
        
        Args:
            current_turn: Mevcut tur sayısı
            all_mcp_results: Tüm turnlardaki MCP analiz sonuçları
            
        Returns:
            True ise sohbet bitmelidir
        """
        # Hard limit
        if current_turn >= self.max_turns:
            return True
        
        # En az 5 turn geçmeli
        if current_turn < 5:
            return False
        
        # TÜM turnlardaki MCP sonuçlarını birleştir
        all_categories = {
            'fruits_vegetables': False,
            'hydration': False,
            'balanced_meals': False,
            'processed_foods': False,
            'meal_timing': False
        }
        
        category_depths = {key: [] for key in all_categories.keys()}
        
        # Her turndan toplanan verileri birleştir
        for mcp_result in all_mcp_results:
            for category in all_categories.keys():
                if category in mcp_result and mcp_result[category].get('detected'):
                    all_categories[category] = True
                    depth = mcp_result[category].get('depth', 'none')
                    if depth != 'none':
                        category_depths[category].append(depth)
        
        # Kaç kategori kapandı?
        covered_count = sum(1 for detected in all_categories.values() if detected)
        
        # Hiçbir kategori kapanmadıysa devam et
        if covered_count == 0:
            return False
        
        # 5 kategori de kapandıysa bitir
        if covered_count == 5:
            # Ama en az 3 tanesi moderate veya deep olmalı
            moderate_deep_count = 0
            for depths in category_depths.values():
                if depths and any(d in ['moderate', 'deep'] for d in depths):
                    moderate_deep_count += 1
            
            if moderate_deep_count >= 3:
                return True
        
        # 7 turn'e ulaştıysa veya 5 turn + 3+ kategori varsa zorla bitir
        if current_turn >= 7:
            return True
        
        # 5 turn + en az 3 kategori kapsandıysa bitir
        if current_turn >= 5 and covered_count >= 3:
            return True
        
        return False
    
    def get_initial_message(self) -> str:
        """
        İlk chatbot mesajını döndürür.
        
        Returns:
            İlk karşılama mesajı
        """
        return ChatbotPrompts.INITIAL_MESSAGE

