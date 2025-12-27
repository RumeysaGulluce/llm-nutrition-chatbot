from openai import AsyncOpenAI
import json
import os
from typing import Dict, List
from .prompts import ScorerPrompts


class RewardModelScorer:
    """
    Reward Model / Scorer sınıfı.
    MCP analiz sonuçlarını kullanarak kategori bazlı puanlama yapar.
    GPT-4-mini kullanır (daha ekonomik).
    """
    
    def __init__(self):
        """Scorer'ı başlatır."""
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable bulunamadı")
        
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = "gpt-4o-mini"
    
    async def calculate_scores(
        self,
        conversation_history: List[Dict[str, str]],
        all_mcp_results: List[Dict]
    ) -> Dict:
        """
        Tam konuşma ve MCP sonuçlarına göre final puanları hesaplar.
        
        Args:
            conversation_history: Tam konuşma geçmişi
            all_mcp_results: Tüm turlardan MCP analiz sonuçları
            
        Returns:
            Kategori bazlı puanlar ve genel değerlendirme
        """
        aggregated_analysis = self._aggregate_mcp_results(all_mcp_results)
        
        scoring_prompt = self._build_scoring_prompt(
            conversation_history,
            aggregated_analysis
        )
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": ScorerPrompts.SYSTEM_PROMPT},
                    {"role": "user", "content": scoring_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.2
            )
            
            result = json.loads(response.choices[0].message.content)
            return self._validate_scores(result)
        except Exception as e:
            return self._error_scores(f"Puanlama hatası: {str(e)}")
    
    def _build_scoring_prompt(
        self,
        conversation_history: List[Dict[str, str]],
        aggregated_analysis: Dict
    ) -> str:
        """
        Puanlama için prompt oluşturur.
        
        Args:
            conversation_history: Konuşma geçmişi
            aggregated_analysis: Toplu MCP analiz sonuçları
            
        Returns:
            Puanlama prompt'u
        """
        conversation_text = self._format_conversation(conversation_history)
        analysis_text = json.dumps(aggregated_analysis, indent=2, ensure_ascii=False)
        
        return ScorerPrompts.get_scoring_prompt(conversation_text, analysis_text)
    
    def _aggregate_mcp_results(self, all_mcp_results: List[Dict]) -> Dict:
        """
        Tüm turlardan gelen MCP sonuçlarını birleştirir.
        
        Args:
            all_mcp_results: Tüm MCP analiz sonuçları
            
        Returns:
            Birleştirilmiş analiz
        """
        categories = [
            "fruits_vegetables",
            "hydration",
            "balanced_meals",
            "processed_foods",
            "meal_timing"
        ]
        
        aggregated = {}
        
        for category in categories:
            category_results = []
            for turn_result in all_mcp_results:
                if category in turn_result:
                    category_results.append(turn_result[category])
            
            if not category_results:
                aggregated[category] = {
                    "detected_count": 0,
                    "max_confidence": 0.0,
                    "max_depth": "none",
                    "all_evidence": [],
                    "signals": []
                }
                continue
            
            detected_results = [r for r in category_results if r.get('detected')]
            
            # Yeni alanları topla (awareness, behavior, negative_context)
            awareness_levels = [r.get('awareness_level') for r in detected_results if r.get('awareness_level')]
            behavior_types = [r.get('behavior_type') for r in detected_results if r.get('behavior_type')]
            has_negative_context = any(r.get('negative_context', False) for r in detected_results)
            
            aggregated[category] = {
                "detected_count": len(detected_results),
                "max_confidence": max(
                    [r.get('confidence', 0.0) for r in category_results],
                    default=0.0
                ),
                "max_depth": self._get_max_depth(category_results),
                "all_evidence": [
                    r.get('evidence', '')
                    for r in detected_results
                    if r.get('evidence')
                ],
                "signals": list(set(
                    signal
                    for r in category_results
                    for signal in r.get('signals', [])
                )),
                # YENİ ALANLAR - Awareness tracking için
                "awareness_levels": awareness_levels,  # Tüm awareness seviyeleri
                "highest_awareness": max(awareness_levels, key=lambda x: ['none', 'low', 'moderate', 'high'].index(x)) if awareness_levels else 'none',
                "behavior_types": behavior_types,  # Tüm davranış tipleri
                "has_negative_context": has_negative_context,  # Negatif bağlam var mı?
                "trying_to_improve": any(r.get('behavior_type') == 'trying_to_improve' for r in detected_results)  # İyileştirme çabası?
            }
        
        return aggregated
    
    def _get_max_depth(self, results: List[Dict]) -> str:
        """
        Sonuçlar arasından maksimum derinliği bulur.
        
        Args:
            results: MCP sonuç listesi
            
        Returns:
            Maksimum derinlik seviyesi
        """
        depth_order = {'none': 0, 'superficial': 1, 'moderate': 2, 'deep': 3}
        max_depth = 'none'
        max_value = 0
        
        for result in results:
            depth = result.get('depth', 'none')
            value = depth_order.get(depth, 0)
            if value > max_value:
                max_value = value
                max_depth = depth
        
        return max_depth
    
    def _format_conversation(self, history: List[Dict[str, str]]) -> str:
        """
        Konuşma geçmişini formatlar.
        
        Args:
            history: Konuşma geçmişi
            
        Returns:
            Formatlanmış konuşma metni
        """
        formatted_lines = []
        for msg in history:
            role = msg['role'].upper()
            content = msg['content']
            formatted_lines.append(f"{role}: {content}")
        
        return "\n\n".join(formatted_lines)
    
    def _validate_scores(self, result: Dict) -> Dict:
        """
        Puanları doğrular ve 0-100 aralığına sınırlar.
        
        Args:
            result: Ham puanlama sonucu
            
        Returns:
            Doğrulanmış puanlama sonucu
        """
        categories = [
            'fruits_vegetables',
            'hydration',
            'balanced_meals',
            'processed_foods',
            'meal_timing'
        ]
        
        for category in categories:
            if category in result and 'score' in result[category]:
                score = result[category]['score']
                result[category]['score'] = max(0, min(100, int(score)))
        
        if 'total_score' in result:
            result['total_score'] = max(0, min(100, int(result['total_score'])))
        else:
            category_scores = [
                result[cat]['score']
                for cat in categories
                if cat in result and 'score' in result[cat]
            ]
            if category_scores:
                result['total_score'] = sum(category_scores) // len(category_scores)
            else:
                result['total_score'] = 0
        
        return result
    
    def _error_scores(self, error_message: str) -> Dict:
        """
        Hata durumunda varsayılan puanları döndürür.
        
        Args:
            error_message: Hata mesajı
            
        Returns:
            Varsayılan puanlama sonucu
        """
        return {
            "fruits_vegetables": {
                "score": 0,
                "evidence": "",
                "reasoning": error_message
            },
            "hydration": {
                "score": 0,
                "evidence": "",
                "reasoning": error_message
            },
            "balanced_meals": {
                "score": 0,
                "evidence": "",
                "reasoning": error_message
            },
            "processed_foods": {
                "score": 0,
                "evidence": "",
                "reasoning": error_message
            },
            "meal_timing": {
                "score": 0,
                "evidence": "",
                "reasoning": error_message
            },
            "total_score": 0,
            "overall_assessment": f"Puanlama hatası: {error_message}"
        }

