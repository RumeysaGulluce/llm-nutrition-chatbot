from openai import AsyncOpenAI
import asyncio
import json
import os
from typing import Dict, List, Optional
from .prompts import MCPPrompts
from .schemas import MCPResponseFormat
from .question_parser import QuestionParser


class MCPAnalyzer:
    """
    Model Context Protocol (MCP) Analyzer.
    5 beslenme kategorisi için özel tespit araçları içerir.
    Her araç bağımsız çalışır ve semantik anlama kullanır.
    """
    
    def __init__(self):
        """MCP Analyzer'ı başlatır."""
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable bulunamadı")
        
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = "gpt-4o-mini"
    
    async def analyze_all_categories(
        self,
        user_message: str,
        conversation_history: List[Dict[str, str]]
    ) -> Dict:
        """
        5 MCP aracını paralel olarak çalıştırır.
        
        Args:
            user_message: Kullanıcının son mesajı
            conversation_history: Önceki konuşma geçmişi
            
        Returns:
            Her kategori için analiz sonuçları içeren dict
        """
        tasks = [
            self.analyze_fruits_vegetables(user_message, conversation_history),
            self.analyze_hydration(user_message, conversation_history),
            self.analyze_balanced_meals(user_message, conversation_history),
            self.analyze_processed_foods(user_message, conversation_history),
            self.analyze_meal_timing(user_message, conversation_history),
        ]
        
        results = await asyncio.gather(*tasks)
        
        return {
            "fruits_vegetables": results[0],
            "hydration": results[1],
            "balanced_meals": results[2],
            "processed_foods": results[3],
            "meal_timing": results[4],
        }
    
    async def analyze_fruits_vegetables(
        self,
        message: str,
        history: List[Dict[str, str]]
    ) -> Dict:
        """MCP Aracı 1: Meyve ve Sebze Tespiti"""
        history_text = self._format_history(history)
        last_bot_question = self._get_last_bot_message(history)
        
        prompt = MCPPrompts.get_fruits_vegetables_prompt(
            message, 
            history_text,
            last_bot_question  # YENİ: Bot'un son sorusunu explicit gönder
        )
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": MCPPrompts.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
                timeout=10.0  # 10 saniye timeout
            )
            
            result = json.loads(response.choices[0].message.content)
            
            # Validation: required fields
            if not all(k in result for k in ["detected", "confidence", "evidence", "depth", "signals"]):
                raise ValueError(f"Incomplete MCP response: {result}")
            
            return result
        except json.JSONDecodeError as e:
            return self._error_response(f"JSON parse error: {str(e)}")
        except Exception as e:
            return self._error_response(f"Meyve/sebze analizi hatası: {str(e)}")
    
    async def analyze_hydration(
        self,
        message: str,
        history: List[Dict[str, str]]
    ) -> Dict:
        """MCP Aracı 2: Hidrasyon Tespiti"""
        history_text = self._format_history(history)
        last_bot_question = self._get_last_bot_message(history)
        
        prompt = MCPPrompts.get_hydration_prompt(
            message, 
            history_text,
            last_bot_question
        )
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": MCPPrompts.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1
            )
            
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            return self._error_response(f"Hidrasyon analizi hatası: {str(e)}")
    
    async def analyze_balanced_meals(
        self,
        message: str,
        history: List[Dict[str, str]]
    ) -> Dict:
        """MCP Aracı 3: Dengeli Öğün Tespiti"""
        history_text = self._format_history(history)
        last_bot_question = self._get_last_bot_message(history)
        
        prompt = MCPPrompts.get_balanced_meals_prompt(
            message, 
            history_text,
            last_bot_question
        )
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": MCPPrompts.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1
            )
            
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            return self._error_response(f"Dengeli öğün analizi hatası: {str(e)}")
    
    async def analyze_processed_foods(
        self,
        message: str,
        history: List[Dict[str, str]]
    ) -> Dict:
        """MCP Aracı 4: İşlenmiş Gıda Farkındalığı Tespiti"""
        history_text = self._format_history(history)
        last_bot_question = self._get_last_bot_message(history)
        
        prompt = MCPPrompts.get_processed_foods_prompt(
            message, 
            history_text,
            last_bot_question
        )
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": MCPPrompts.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1
            )
            
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            return self._error_response(f"İşlenmiş gıda analizi hatası: {str(e)}")
    
    async def analyze_meal_timing(
        self,
        message: str,
        history: List[Dict[str, str]]
    ) -> Dict:
        """MCP Aracı 5: Öğün Zamanlaması Tespiti"""
        history_text = self._format_history(history)
        last_bot_question = self._get_last_bot_message(history)
        
        prompt = MCPPrompts.get_meal_timing_prompt(
            message, 
            history_text,
            last_bot_question
        )
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": MCPPrompts.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1
            )
            
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            return self._error_response(f"Öğün zamanlaması analizi hatası: {str(e)}")
    
    def _format_history(self, history: List[Dict[str, str]]) -> str:
        """
        Konuşma geçmişini formatlar.
        SON BOT SORUSUNU highlight eder (kısa cevaplar için önemli!)
        """
        if not history:
            return "Önceki konuşma yok"
        
        formatted_messages = []
        recent_history = history[-5:]  # Son 5 mesaj (daha fazla context)
        
        for i, msg in enumerate(recent_history):
            role = msg['role'].upper()
            content = msg['content']
            
            # Son assistant mesajını highlight et (kısa cevaplar için kritik!)
            if role == 'ASSISTANT' and i == len(recent_history) - 2:
                formatted_messages.append(f"→ {role} (SON SORU): {content}")
            else:
                formatted_messages.append(f"{role}: {content}")
        
        return "\n".join(formatted_messages)
    
    def _get_last_bot_message(self, history: List[Dict[str, str]]) -> Optional[str]:
        """
        Konuşma geçmişinden son bot mesajını getirir.
        
        Args:
            history: Konuşma geçmişi
            
        Returns:
            Son bot mesajı veya None
        """
        for msg in reversed(history):
            if msg['role'] in ['assistant', 'bot']:
                return msg['content']
        return None
    
    def _error_response(self, error_message: str) -> Dict:
        """Hata durumunda standart yanıt döndürür."""
        return {
            "detected": False,
            "confidence": 0.0,
            "evidence": "",
            "depth": "none",
            "signals": [],
            "error": error_message
        }
