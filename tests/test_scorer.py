import pytest
from apps.chatbot.scorer import RewardModelScorer


@pytest.mark.asyncio
class TestRewardModelScorer:
    """Scorer testleri."""
    
    async def test_calculate_scores_structure(self):
        """Doğru yapıda puan döndürür."""
        scorer = RewardModelScorer()
        
        conversation = [
            {"role": "assistant", "content": "Merhaba!"},
            {"role": "user", "content": "Günde 5 porsiyon sebze ve 2 litre su tüketiyorum"}
        ]
        
        mcp_results = [{
            "fruits_vegetables": {
                "detected": True,
                "confidence": 0.9,
                "depth": "moderate",
                "evidence": "5 porsiyon sebze",
                "signals": ["günlük alım", "miktar"]
            },
            "hydration": {
                "detected": True,
                "confidence": 0.9,
                "depth": "moderate",
                "evidence": "2 litre su",
                "signals": ["miktar"]
            },
            "balanced_meals": {
                "detected": False,
                "confidence": 0.0,
                "depth": "none",
                "evidence": "",
                "signals": []
            },
            "processed_foods": {
                "detected": False,
                "confidence": 0.0,
                "depth": "none",
                "evidence": "",
                "signals": []
            },
            "meal_timing": {
                "detected": False,
                "confidence": 0.0,
                "depth": "none",
                "evidence": "",
                "signals": []
            }
        }]
        
        scores = await scorer.calculate_scores(conversation, mcp_results)
        
        assert 'fruits_vegetables' in scores
        assert 'hydration' in scores
        assert 'balanced_meals' in scores
        assert 'processed_foods' in scores
        assert 'meal_timing' in scores
        assert 'total_score' in scores
        
        assert 0 <= scores['total_score'] <= 100
    
    async def test_score_validation(self):
        """Puanlar 0-100 aralığında olmalı."""
        scorer = RewardModelScorer()
        
        result = {
            "fruits_vegetables": {"score": 150},
            "hydration": {"score": -10},
            "balanced_meals": {"score": 50},
            "processed_foods": {"score": 30},
            "meal_timing": {"score": 40}
        }
        
        validated = scorer._validate_scores(result)
        
        assert validated['fruits_vegetables']['score'] == 100
        assert validated['hydration']['score'] == 0
        assert validated['balanced_meals']['score'] == 50
    
    def test_aggregate_mcp_results_empty(self):
        """Boş MCP sonuçlarını işler."""
        scorer = RewardModelScorer()
        
        aggregated = scorer._aggregate_mcp_results([])
        
        assert 'fruits_vegetables' in aggregated
        assert aggregated['fruits_vegetables']['detected_count'] == 0
        assert aggregated['fruits_vegetables']['max_confidence'] == 0.0
    
    def test_aggregate_mcp_results_multiple(self):
        """Birden fazla MCP sonucunu birleştirir."""
        scorer = RewardModelScorer()
        
        mcp_results = [
            {
                "fruits_vegetables": {
                    "detected": True,
                    "confidence": 0.7,
                    "depth": "moderate",
                    "evidence": "meyve yiyorum",
                    "signals": ["günlük"]
                }
            },
            {
                "fruits_vegetables": {
                    "detected": True,
                    "confidence": 0.9,
                    "depth": "deep",
                    "evidence": "5 porsiyon renkli sebze",
                    "signals": ["miktar", "çeşitlilik"]
                }
            }
        ]
        
        aggregated = scorer._aggregate_mcp_results(mcp_results)
        
        assert aggregated['fruits_vegetables']['detected_count'] == 2
        assert aggregated['fruits_vegetables']['max_confidence'] == 0.9
        assert aggregated['fruits_vegetables']['max_depth'] == 'deep'
        assert len(aggregated['fruits_vegetables']['all_evidence']) == 2
    
    def test_get_max_depth(self):
        """Maksimum derinliği bulur."""
        scorer = RewardModelScorer()
        
        results = [
            {"depth": "superficial"},
            {"depth": "moderate"},
            {"depth": "none"}
        ]
        
        max_depth = scorer._get_max_depth(results)
        assert max_depth == "moderate"
        
        results_deep = [
            {"depth": "superficial"},
            {"depth": "deep"},
            {"depth": "moderate"}
        ]
        
        max_depth = scorer._get_max_depth(results_deep)
        assert max_depth == "deep"
    
    def test_format_conversation(self):
        """Konuşmayı formatlar."""
        scorer = RewardModelScorer()
        
        history = [
            {"role": "assistant", "content": "Merhaba"},
            {"role": "user", "content": "Selam"}
        ]
        
        formatted = scorer._format_conversation(history)
        
        assert "ASSISTANT: Merhaba" in formatted
        assert "USER: Selam" in formatted

