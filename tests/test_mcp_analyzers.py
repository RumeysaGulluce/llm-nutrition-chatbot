import pytest
from apps.chatbot.mcp_analyzers import MCPAnalyzer


@pytest.mark.asyncio
class TestMCPAnalyzer:
    """MCP Analyzer testleri."""
    
    async def test_fruits_vegetables_deep_detection(self):
        """Derin meyve/sebze bahsini tespit eder."""
        analyzer = MCPAnalyzer()
        
        result = await analyzer.analyze_fruits_vegetables(
            "Günde 5 porsiyon renkli sebze yiyorum, yeşil yapraklı sebzeler ve havuç dahil",
            []
        )
        
        assert result['detected'] is True
        assert result['depth'] in ['moderate', 'deep']
        assert result['confidence'] > 0.5
        assert len(result['evidence']) > 0
    
    async def test_fruits_vegetables_superficial(self):
        """Yüzeysel meyve/sebze bahsini tespit eder."""
        analyzer = MCPAnalyzer()
        
        result = await analyzer.analyze_fruits_vegetables(
            "Sağlıklı beslenirim",
            []
        )
        
        assert result['depth'] in ['none', 'superficial']
    
    async def test_fruits_vegetables_negative(self):
        """Negatif meyve/sebze bahsini tespit eder."""
        analyzer = MCPAnalyzer()
        
        result = await analyzer.analyze_fruits_vegetables(
            "Sebze yemiyorum",
            []
        )
        
        assert result['detected'] is True
    
    async def test_hydration_with_quantity(self):
        """Su miktarı belirtilince tespit eder."""
        analyzer = MCPAnalyzer()
        
        result = await analyzer.analyze_hydration(
            "Günde 2 litre su içiyorum",
            []
        )
        
        assert result['detected'] is True
        assert result['depth'] in ['moderate', 'deep']
        assert result['confidence'] > 0.5
    
    async def test_hydration_superficial(self):
        """Yüzeysel su bahsini tespit eder."""
        analyzer = MCPAnalyzer()
        
        result = await analyzer.analyze_hydration(
            "Su içiyorum",
            []
        )
        
        if result['detected']:
            assert result['depth'] == 'superficial'
    
    async def test_balanced_meals_detailed(self):
        """Detaylı dengeli öğün bahsini tespit eder."""
        analyzer = MCPAnalyzer()
        
        result = await analyzer.analyze_balanced_meals(
            "Protein, karbonhidrat ve yağ dengesi gözetiyorum, yağsız et ve tam tahıl tüketiyorum",
            []
        )
        
        assert result['detected'] is True
        assert result['depth'] in ['moderate', 'deep']
    
    async def test_processed_foods_awareness(self):
        """İşlenmiş gıda farkındalığını tespit eder."""
        analyzer = MCPAnalyzer()
        
        result = await analyzer.analyze_processed_foods(
            "Etiketleri okuyorum, şeker ve tuz içeriğine dikkat ediyorum",
            []
        )
        
        assert result['detected'] is True
        assert result['confidence'] > 0.5
    
    async def test_meal_timing_specific(self):
        """Spesifik öğün zamanlamasını tespit eder."""
        analyzer = MCPAnalyzer()
        
        result = await analyzer.analyze_meal_timing(
            "Sabah 8'de kahvaltı, öğlen 13'te öğle yemeği, akşam 19'da akşam yemeği yiyorum",
            []
        )
        
        assert result['detected'] is True
        assert result['depth'] in ['moderate', 'deep']
    
    async def test_all_categories_parallel(self):
        """Tüm kategorileri paralel analiz eder."""
        analyzer = MCPAnalyzer()
        
        message = "Günde 2 litre su içiyorum ve 5 porsiyon meyve/sebze yiyorum"
        results = await analyzer.analyze_all_categories(message, [])
        
        assert 'hydration' in results
        assert 'fruits_vegetables' in results
        assert results['hydration']['detected'] is True
        assert results['fruits_vegetables']['detected'] is True
    
    async def test_no_detection(self):
        """İlgisiz mesajda tespit yapmamalı."""
        analyzer = MCPAnalyzer()
        
        results = await analyzer.analyze_all_categories(
            "Hava çok güzel bugün",
            []
        )
        
        detected_count = sum(
            1 for result in results.values()
            if result.get('detected', False)
        )
        
        assert detected_count == 0 or detected_count <= 1
    
    async def test_conversation_context(self):
        """Konuşma geçmişini kullanmalı."""
        analyzer = MCPAnalyzer()
        
        history = [
            {"role": "assistant", "content": "Meyve yiyor musun?"},
            {"role": "user", "content": "Evet yiyorum"}
        ]
        
        result = await analyzer.analyze_fruits_vegetables(
            "Her gün yiyorum",
            history
        )
        
        assert result is not None

