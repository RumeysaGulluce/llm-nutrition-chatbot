"""
Scorer için prompt şablonları.
Puanlama sistemi prompt'ları.
"""


class ScorerPrompts:
    """Scorer prompt'ları."""
    
    SYSTEM_PROMPT = "Sen hassas bir puanlama sistemisin. Sadece geçerli JSON ve tam sayı puanlar döndür."
    
    @staticmethod
    def get_scoring_prompt(conversation_text: str, mcp_analysis_text: str) -> str:
        """
        Puanlama için prompt oluşturur.
        
        Args:
            conversation_text: Formatlanmış konuşma metni
            mcp_analysis_text: Formatlanmış MCP analiz sonuçları
            
        Returns:
            Puanlama prompt'u
        """
        return f"""
Sen bir beslenme puanlama sistemisin. 0-100 arası hassas puanlar üret.

TAM KONUŞMA:
{conversation_text}

MCP ANALİZ ÖZETİ:
{mcp_analysis_text}

PUANLAMA KURALLARI (KRİTİK - MUTLAKA UYULMALI):

Her kategori için (Meyve/Sebzeler, Hidrasyon, Dengeli Öğünler, İşlenmiş Gıdalar, Öğün Zamanlaması):

**0-20**: 
  - Kategori hiç bahsedilmedi (MCP detected=false tüm turnlarda)
  - VEYA sadece negatif bağlamda bahsedildi (ör: "hiç meyve yemem", "su içmiyorum")
  - VEYA kullanıcı direkt kötü alışkanlık belirtti (processed foods için "çok fast food yiyorum")

**21-40**: 
  - Yüzeysel bahsedildi ama detay yok (ör: "Sağlıklı beslenirim", "Su içerim")
  - MCP confidence < 0.5 VE depth=superficial

**41-60**: 
  - Bazı detaylar var ama eksik (ör: "Her gün meyve yiyorum", "Günde 2 litre su")
  - MCP confidence 0.5-0.7 VE depth=moderate

**61-80**: 
  - İyi detay ve anlayış (ör: "Günde 5 porsiyon çeşitli sebze yiyorum")
  - MCP confidence 0.7-0.85 VE depth=moderate-deep

**81-100**: 
  - Derin, spesifik bilgi (ör: "Besin çeşitliliği için yeşil yapraklı, haç çiçeği ve kök sebzeler dahil 5 porsiyon renkli sebze, sabah akşam düzenli, mevsimlik taze ürünler")
  - MCP confidence > 0.85 VE depth=deep
  - Birden fazla turnda tutarlı bahsetme

ÖZEL KURALLAR:
- MCP analiz güven skorlarını GÜÇLÜ sinyal olarak kullan - bu en önemli faktör!
- MCP detected=false TÜM turnlarda → O kategori MUTLAKA 0-20 puan!
- Negatif bağlam (has_negative_context=true) → Düşük puan (max 30)
- Belirsiz/genel cevaplar → 21-40 arası
- Spesifik sayılar, miktar, detaylar → Bonus puan
- Turlar boyunca tutarlı bahsetme → Bonus puan

**YENİ - AWARENESS BONUS (ÇOK ÖNEMLİ!):**
- highest_awareness="high" → +15-20 puan bonus!
  (Kullanıcı "bırakmalıyım", "çalışıyorum", "dikkat ediyorum" diyorsa)
- trying_to_improve=true → +10 puan bonus!
  (Kullanıcı aktif olarak iyileştirmeye çalışıyorsa)
- behavior_type içinde "avoidance" → Yüksek puan (70+)
  (Kullanıcı sağlıksız şeylerden kaçınıyorsa)

**ÖRNEK HESAPLAMA - İşlenmiş Gıdalar:**
```
Senaryo 1: "burger yerim" + "şekeri bırakmalıyım"
  - Tüketim: yüksek → Base: 20
  - highest_awareness: "high" → +20 bonus
  - trying_to_improve: true → +10 bonus
  = 50/100 [OK]

Senaryo 2: "günlük çikolata yerim" (awareness yok)
  - Tüketim: günlük → Base: 15
  - awareness: "none" → bonus yok
  = 15-20/100

Senaryo 3: "işlenmiş gıdalardan kaçınırım"
  - behavior_type: "avoidance" → 75+
  - awareness: "high" → +10 bonus
  = 85/100
```

- İşlenmiş Gıdalar için: Bahsedilmedi = 10-20 (neutral), "Yemiyorum" = 70+, "Çok yiyorum" = 10-30

SADECE bu JSON yapısını döndür:
{{
    "fruits_vegetables": {{
        "score": 0-100,
        "evidence": "konuşmadan alıntı veya 'Hiç bahsedilmedi'",
        "reasoning": "neden bu puan (MCP bulgularıyla destekle)"
    }},
    "hydration": {{
        "score": 0-100,
        "evidence": "alıntı veya 'Hiç bahsedilmedi'",
        "reasoning": "neden (MCP bulgularıyla)"
    }},
    "balanced_meals": {{
        "score": 0-100,
        "evidence": "alıntı veya 'Hiç bahsedilmedi'",
        "reasoning": "neden (MCP bulgularıyla)"
    }},
    "processed_foods": {{
        "score": 0-100,
        "evidence": "alıntı veya 'Hiç bahsedilmedi'",
        "reasoning": "neden (MCP bulgularıyla)"
    }},
    "meal_timing": {{
        "score": 0-100,
        "evidence": "alıntı veya 'Hiç bahsedilmedi'",
        "reasoning": "neden (MCP bulgularıyla)"
    }},
    "total_score": 0-100,
    "overall_assessment": "kullanıcının beslenme bilgisinin kısa özeti"
}}
"""
