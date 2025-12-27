"""
Response format şemaları.
OpenAI API için JSON yapıları.
"""

from typing import Dict, Any


class MCPResponseFormat:
    """MCP Analyzer için response formatı."""
    
    @staticmethod
    def get_schema() -> Dict[str, Any]:
        """MCP analiz sonucu JSON şeması."""
        return {
            "type": "object",
            "properties": {
                "detected": {
                    "type": "boolean",
                    "description": "Kategori tespit edildi mi?"
                },
                "confidence": {
                    "type": "number",
                    "minimum": 0.0,
                    "maximum": 1.0,
                    "description": "Tespit güven skoru"
                },
                "evidence": {
                    "type": "string",
                    "description": "Kullanıcıdan tam alıntı"
                },
                "depth": {
                    "type": "string",
                    "enum": ["none", "superficial", "moderate", "deep"],
                    "description": "Bahsetme derinliği"
                },
                "signals": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tespit edilen spesifik konular"
                },
                "negative_context": {
                    "type": "boolean",
                    "description": "Olumsuz bağlamda mı bahsedildi?"
                },
                "awareness_level": {
                    "type": "string",
                    "enum": ["none", "low", "moderate", "high"],
                    "description": "Farkındalık seviyesi"
                },
                "behavior_type": {
                    "type": "string",
                    "enum": ["unknown", "consumption", "avoidance", "trying_to_improve"],
                    "description": "Davranış tipi"
                }
            },
            "required": ["detected", "confidence", "evidence", "depth", "signals", "negative_context"]
        }


class ScorerResponseFormat:
    """Scorer için response formatı."""
    
    @staticmethod
    def get_schema() -> Dict[str, Any]:
        """Puanlama sonucu JSON şeması."""
        category_schema = {
            "type": "object",
            "properties": {
                "score": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "0-100 arası puan"
                },
                "evidence": {
                    "type": "string",
                    "description": "Konuşmadan alıntı"
                },
                "reasoning": {
                    "type": "string",
                    "description": "Puanın gerekçesi"
                }
            },
            "required": ["score", "evidence", "reasoning"]
        }
        
        return {
            "type": "object",
            "properties": {
                "fruits_vegetables": category_schema,
                "hydration": category_schema,
                "balanced_meals": category_schema,
                "processed_foods": category_schema,
                "meal_timing": category_schema,
                "total_score": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Toplam puan"
                },
                "overall_assessment": {
                    "type": "string",
                    "description": "Genel değerlendirme"
                }
            },
            "required": [
                "fruits_vegetables",
                "hydration",
                "balanced_meals",
                "processed_foods",
                "meal_timing",
                "total_score",
                "overall_assessment"
            ]
        }


class ChatbotResponseFormat:
    """Chatbot için özel response formatı yok (serbest metin)."""
    
    @staticmethod
    def get_schema() -> None:
        """Chatbot serbest metin döndürür."""
        return None

