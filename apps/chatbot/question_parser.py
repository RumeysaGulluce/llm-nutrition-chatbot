"""
Question Parser - Bot mesajlarından soruları çıkarır ve kategorilere eşler.
Short answer handling için kritik!
"""

import re
from typing import List, Dict, Optional


class QuestionParser:
    """Bot mesajlarını parse eder ve soruları kategorilere eşler."""
    
    # Kategori keyword'leri
    CATEGORY_KEYWORDS = {
        "hydration": [
            "su", "water", "içmek", "drink", "hidrasyon", "hydration",
            "çay", "tea", "sıvı", "liquid", "bardak su"
        ],
        "fruits_vegetables": [
            "meyve", "fruit", "sebze", "vegetable", "salata", "salad",
            "porsiyon", "portion", "vitamin"
        ],
        "balanced_meals": [
            "protein", "karbonhidrat", "carb", "yağ", "fat",
            "dengeli", "balance", "makro", "macro", "besin",
            "kahvaltı", "breakfast", "öğle", "lunch", "akşam", "dinner"
        ],
        "processed_foods": [
            "işlenmiş", "processed", "hazır", "ready-made", "paketli", "packaged",
            "katkı", "additive", "şeker", "sugar", "tuz", "salt",
            "fast food", "burger", "cips", "chips", "çikolata", "chocolate"
        ],
        "meal_timing": [
            "saat", "time", "zaman", "timing", "düzenli", "regular",
            "öğün", "meal", "kahvaltı", "breakfast", "öğle", "lunch",
            "akşam", "dinner", "ara öğün", "snack"
        ]
    }
    
    @staticmethod
    def extract_questions(bot_message: str) -> List[str]:
        """
        Bot mesajından soruları çıkarır.
        
        Args:
            bot_message: Bot'un mesajı
            
        Returns:
            Soru listesi
        """
        # Soru işareti ile biten cümleleri bul
        sentences = bot_message.split('.')
        questions = []
        
        for sentence in sentences:
            # Soru işareti varsa
            if '?' in sentence:
                # Her soru işaretinden sonra split
                sub_questions = sentence.split('?')
                for q in sub_questions:
                    q = q.strip()
                    if q and len(q) > 5:  # Çok kısa değilse
                        questions.append(q + '?')
        
        return questions
    
    @staticmethod
    def categorize_question(question: str) -> List[str]:
        """
        Soruyu kategorilere eşler.
        
        Args:
            question: Soru metni
            
        Returns:
            İlgili kategori listesi
        """
        question_lower = question.lower()
        matched_categories = []
        
        for category, keywords in QuestionParser.CATEGORY_KEYWORDS.items():
            for keyword in keywords:
                if keyword in question_lower:
                    if category not in matched_categories:
                        matched_categories.append(category)
                    break
        
        return matched_categories
    
    @staticmethod
    def is_short_answer(user_message: str) -> bool:
        """
        Kullanıcının cevabı kısa mı?
        
        Args:
            user_message: Kullanıcı mesajı
            
        Returns:
            True ise kısa cevap
        """
        words = user_message.strip().split()
        
        # 3 kelimeden azsa kısa
        if len(words) > 3:
            return False
        
        # Kısa cevap keyword'leri
        short_answer_keywords = [
            # Olumlu
            "evet", "yes", "uh-huh", "tamam", "ok", "okay",
            "yaparım", "yaparım", "yerim", "içerim", "ederim",
            "var", "vardır", "severim",
            
            # Olumsuz
            "hayır", "no", "nope", "yok", "yoktur",
            "yapmam", "yemem", "içmem", "etmem", "sevmem",
            
            # Belirsiz
            "bilmem", "bilmiyorum", "emin değilim", "bazen", "nadiren"
        ]
        
        message_lower = user_message.lower()
        return any(keyword in message_lower for keyword in short_answer_keywords)
    
    @staticmethod
    def get_answer_type(user_message: str) -> str:
        """
        Cevap tipi: affirmative/negative/uncertain
        
        Args:
            user_message: Kullanıcı mesajı
            
        Returns:
            Cevap tipi
        """
        message_lower = user_message.lower()
        
        affirmative = ["evet", "yes", "yaparım", "yerim", "içerim", "ederim", "var", "severim"]
        negative = ["hayır", "no", "yapmam", "yemem", "içmem", "etmem", "yok", "sevmem"]
        
        if any(word in message_lower for word in affirmative):
            return "affirmative"
        elif any(word in message_lower for word in negative):
            return "negative"
        else:
            return "uncertain"
    
    @staticmethod
    def parse_bot_message(bot_message: str) -> Dict:
        """
        Bot mesajını tam parse et.
        
        Args:
            bot_message: Bot'un mesajı
            
        Returns:
            Parse sonucu
        """
        questions = QuestionParser.extract_questions(bot_message)
        
        parsed = {
            "has_multiple_questions": len(questions) > 1,
            "question_count": len(questions),
            "questions": [],
            "primary_question": None,
            "primary_categories": []
        }
        
        for q in questions:
            categories = QuestionParser.categorize_question(q)
            parsed["questions"].append({
                "text": q,
                "categories": categories
            })
        
        # Son soruyu primary olarak işaretle (genelde cevap buna verilir)
        if questions:
            parsed["primary_question"] = questions[-1]
            parsed["primary_categories"] = QuestionParser.categorize_question(questions[-1])
        
        return parsed
    
    @staticmethod
    def build_mcp_context(
        bot_message: str,
        user_message: str
    ) -> Optional[Dict]:
        """
        MCP için context oluştur (short answer handling).
        
        Args:
            bot_message: Bot'un mesajı
            user_message: Kullanıcı mesajı
            
        Returns:
            MCP context veya None
        """
        if not QuestionParser.is_short_answer(user_message):
            return None  # Uzun cevap, normal MCP yeterli
        
        parsed = QuestionParser.parse_bot_message(bot_message)
        answer_type = QuestionParser.get_answer_type(user_message)
        
        return {
            "is_short_answer": True,
            "answer_type": answer_type,  # affirmative/negative/uncertain
            "bot_asked_multiple": parsed["has_multiple_questions"],
            "primary_question": parsed["primary_question"],
            "expected_categories": parsed["primary_categories"],
            "all_questions": parsed["questions"]
        }


# Kullanım örneği
if __name__ == "__main__":
    # Test
    bot_msg = "Kahvaltıda ne yersin? Ayrıca gün boyunca yeterince su içmeye dikkat ediyor musun?"
    user_msg = "evet"
    
    context = QuestionParser.build_mcp_context(bot_msg, user_msg)
    print(f"Context: {context}")
    
    # Output:
    # {
    #     "is_short_answer": True,
    #     "answer_type": "affirmative",
    #     "bot_asked_multiple": True,
    #     "primary_question": "Ayrıca gün boyunca yeterince su içmeye dikkat ediyor musun?",
    #     "expected_categories": ["hydration"],
    #     "all_questions": [
    #         {"text": "Kahvaltıda ne yersin?", "categories": ["balanced_meals", "meal_timing"]},
    #         {"text": "su içmeye dikkat ediyor musun?", "categories": ["hydration"]}
    #     ]
    # }

