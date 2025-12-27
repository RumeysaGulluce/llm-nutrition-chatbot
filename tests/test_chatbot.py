import pytest
from apps.chatbot.bot import NutritionChatbot


@pytest.mark.asyncio
class TestNutritionChatbot:
    """Chatbot testleri."""
    
    async def test_initial_message(self):
        """İlk mesajı döndürür."""
        chatbot = NutritionChatbot()
        message = chatbot.get_initial_message()
        
        assert message is not None
        assert len(message) > 0
        assert isinstance(message, str)
    
    async def test_respond_generates_message(self):
        """Bot yanıt üretir."""
        chatbot = NutritionChatbot()
        
        user_message = "Günde 3 öğün yiyorum"
        history = [
            {"role": "assistant", "content": "Merhaba!"},
            {"role": "user", "content": "Merhaba"}
        ]
        mcp_analysis = {
            "fruits_vegetables": {"detected": False},
            "hydration": {"detected": False},
            "balanced_meals": {"detected": False},
            "processed_foods": {"detected": False},
            "meal_timing": {"detected": True, "depth": "moderate"}
        }
        
        response = await chatbot.respond(
            user_message,
            history,
            mcp_analysis,
            current_turn=1
        )
        
        assert response is not None
        assert len(response) > 0
        assert isinstance(response, str)
    
    async def test_should_end_at_max_turns(self):
        """Maksimum turda bitmelidir."""
        chatbot = NutritionChatbot()
        
        mcp_analysis = {
            "fruits_vegetables": {"detected": False, "depth": "none"},
            "hydration": {"detected": False, "depth": "none"},
            "balanced_meals": {"detected": False, "depth": "none"},
            "processed_foods": {"detected": False, "depth": "none"},
            "meal_timing": {"detected": False, "depth": "none"}
        }
        
        should_end = chatbot.should_end_conversation(7, mcp_analysis)
        assert should_end is True
    
    async def test_should_not_end_early(self):
        """Erken bitmemelidir."""
        chatbot = NutritionChatbot()
        
        mcp_analysis = {
            "fruits_vegetables": {"detected": False, "depth": "none"},
            "hydration": {"detected": False, "depth": "none"},
            "balanced_meals": {"detected": False, "depth": "none"},
            "processed_foods": {"detected": False, "depth": "none"},
            "meal_timing": {"detected": False, "depth": "none"}
        }
        
        should_end = chatbot.should_end_conversation(3, mcp_analysis)
        assert should_end is False
    
    async def test_should_end_when_all_deep(self):
        """Tüm kategoriler deep ise bitmelidir."""
        chatbot = NutritionChatbot()
        
        mcp_analysis = {
            "fruits_vegetables": {"detected": True, "depth": "deep"},
            "hydration": {"detected": True, "depth": "deep"},
            "balanced_meals": {"detected": True, "depth": "moderate"},
            "processed_foods": {"detected": True, "depth": "moderate"},
            "meal_timing": {"detected": True, "depth": "deep"}
        }
        
        should_end = chatbot.should_end_conversation(5, mcp_analysis)
        assert should_end is True
    
    def test_get_covered_categories(self):
        """Kapsanan kategorileri bulur."""
        chatbot = NutritionChatbot()
        
        mcp_analysis = {
            "fruits_vegetables": {"detected": True},
            "hydration": {"detected": False},
            "balanced_meals": {"detected": True},
            "processed_foods": {"detected": False},
            "meal_timing": {"detected": False}
        }
        
        covered = chatbot._get_covered_categories(mcp_analysis)
        assert len(covered) == 2
        assert "Meyve/Sebze" in covered
        assert "Dengeli Öğünler" in covered
    
    def test_get_uncovered_categories(self):
        """Kapsamadığı kategorileri bulur."""
        chatbot = NutritionChatbot()
        
        mcp_analysis = {
            "fruits_vegetables": {"detected": True},
            "hydration": {"detected": False},
            "balanced_meals": {"detected": True},
            "processed_foods": {"detected": False},
            "meal_timing": {"detected": False}
        }
        
        uncovered = chatbot._get_uncovered_categories(mcp_analysis)
        assert len(uncovered) == 3
        assert "Hidrasyon" in uncovered

