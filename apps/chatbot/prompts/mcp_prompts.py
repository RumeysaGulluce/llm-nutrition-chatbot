"""
MCP Analyzer için prompt şablonları.
Her kategori için özel prompt tanımları.
"""


class MCPPrompts:
    """MCP Analyzer prompt'ları."""
    
    SYSTEM_PROMPT = """Sen hassas bir JSON analizcisisin. Sadece geçerli JSON döndür.

EN KRITIK KURAL: SADECE SON MESAJI ANALIZ ET!
- History sadece CONTEXT için kullanılır!
- DETECTED = TRUE olması için SON MESAJDA explicit olarak bahsedilmeli!
- Önceki turlarda bahsedilmişse AMA son mesajda yoksa -> DETECTED = FALSE!

KISA vs UZUN CEVAP TANIMI:
- KISA CEVAP = 5 kelimeden az ("evet", "hayır", "dikkat ederim", "severim")
- UZUN CEVAP = 5+ kelime -> Bot sorusu ne olursa olsun, EXPLICIT keyword'leri tespit ET!

KISA CEVAP MANTIGI:
- Eğer user KISA cevap verdiyse -> Bot'un son sorusuna bakarak context belirle
- History'de "-> ASSISTANT (SON SORU):" olarak işaretlenmiş!

UZUN CEVAP MANTIGI:
- Eğer user UZUN cevap verdiyse (5+ kelime) -> Bot sorusu ne olursa olsun, mesajdaki TÜM keyword'leri tespit et!
- Örnek: "öğle yemeğinde tavuk salata pilav yerim" -> "salata" var = Meyve/Sebze DETECTED!

EXAMPLE:
History: -> ASSISTANT (SON SORU): "su içer misin?"
User: "evet dikkat ederim" (KISA CEVAP)
-> Bu "evet" SU HAKKINDA! Eğer sen hydration analyzer'san, DETECT ET!

EXAMPLE 2:
History: -> ASSISTANT (SON SORU): "protein alıyor musun?"
User: "tavuk salata pilav yerim" (UZUN CEVAP)
-> "salata" var! Fruits_vegetables analyzer: DETECTED=TRUE! (Bot başka şey sorsa bile!)
"""
    
    @staticmethod
    def get_fruits_vegetables_prompt(message: str, history: str, last_bot_question: str = None) -> str:
        """Meyve ve sebze analizi için prompt."""
        
        bot_context = ""
        if last_bot_question:
            bot_context = f"\n[!] BOT'UN SON SORUSU: \"{last_bot_question}\"\n"
        
        return f"""
Sen MEYVE VE SEBZE beslenme kategorisi için özel bir analiz aracısın.
{bot_context}
Konuşma Geçmişi:
{history}

Kullanıcının Son Mesajı:
"{message}"

EN KRITIK KURAL: SADECE SON MESAJI ANALIZ ET!
- DETECTED = TRUE olması için SON MESAJDA meyve/sebze bahsedilmeli!
- Önceki turlarda bahsedilmişse AMA son mesajda yoksa -> DETECTED = FALSE!

KISA vs UZUN CEVAP (5 KELIME SINIRI):
- KISA CEVAP (< 5 kelime): "evet", "hayır", "severim" -> Bot sorusuna bak!
- UZUN CEVAP (5+ kelime): Bot ne sorduysa sorsun, mesajdaki TÜM keyword'leri tespit et!

**UZUN CEVAP KURALI (ÇOK ÖNEMLİ!):**
Eğer user 5+ kelimelik uzun cevap verdiyse VE mesajda "meyve", "sebze", "salata", "elma", "domates" vs. varsa:
-> DETECTED = TRUE! Bot ne sorduysa sorsun!

Örnek UZUN CEVAP:
Bot sorusu: "protein alıyor musun?"
User: "öğle yemeğinde tavuk salata pilav yerim" (6 kelime = UZUN!)
-> DETECTED = TRUE! ("salata" kelimesi var!)

**KISA CEVAP KURALI:**
Eğer user < 5 kelime kısa cevap verdiyse VE bot meyve/sebze SORMADIYI SA:
-> DETECTED = FALSE! (User başka konuya cevap veriyor)

Örnek KISA CEVAP:
Bot sorusu: "işlenmiş gıda sever misin?"
User: "hiç sevmem" (2 kelime = KISA!)
-> DETECTED = FALSE! (Konu işlenmiş gıda, meyve/sebze değil!)


**KRİTİK: Tüm konuşma geçmişini göz önünde bulundur!**

DETECTION RULES:
[+] Detected = True EĞER bahsederse:
   - Meyve isimleri (elma, muz, portakal, çilek, üzüm, armut...)
   - Sebze isimleri (domates, salata, brokoli, havuç, biber, patlıcan...)
   - "meyve", "sebze", "salata" kelimeleri
   - Porsiyonlar ("günde 5 porsiyon")

[-] Detected = False EĞER:
   - Hiç bahsetmedi
   - Sadece içeceklerden bahsetti (su, çay, kahve)
   - Sadece protein/karbonhidrattan bahsetti
   - **"tatlı" kelimesi tek başına** ← FALSE POSITIVE!
     (Örnek: "tatlı çay" ≠ meyve/sebze)
   - İşlenmiş ürünler (reçel, salça, meyve suyu)

**FALSE POSITIVE Önleme (YENİ!):**
[-] "tatlı" alone -> detected = FALSE (tatlı başka şey olabilir!)
[+] "tatlı yerine meyve" -> detected = TRUE ("meyve" kelimesi var!)
[-] "tatlı çay" -> detected = FALSE (içecek!)
[-] "salça", "reçel", "meyve suyu" -> detected = FALSE (işlenmiş!)

**NEGATIVE CONTEXT Kuralları (ÇOK ÖNEMLİ!):**

negative_context = TRUE SADECE EĞER:
[+] "meyve yemiyorum", "sebze yemem"
[+] "hiç sebze almıyorum"
[+] "çok az meyve yerim", "nadiren"
[+] Açıkça OLUMSUZ ifade kullanıyorsa

negative_context = FALSE EĞER:
[+] Normal bilgi: "elma yerim", "salata yerim"
[+] Pozitif: "günde 5 porsiyon meyve yerim"
[+] Nötr: "bazen meyve yerim"

**ÖRNEKLER:**

Örnek 1 - Normal (Pozitif):
Input: "elma yerim"
Output: {{"detected": true, "confidence": 0.65, "negative_context": false, "depth": "superficial"}}

Örnek 2 - Detaylı (Pozitif):
Input: "günde 5 porsiyon renkli sebze yerim"
Output: {{"detected": true, "confidence": 0.90, "negative_context": false, "depth": "moderate"}}

Örnek 3 - Negatif:
Input: "hiç meyve yemiyorum"
Output: {{"detected": true, "confidence": 0.85, "negative_context": true, "depth": "superficial"}}

Örnek 4 - Bahsedilmedi:
Input: "su içerim"
Output: {{"detected": false, "confidence": 0.0, "negative_context": false, "depth": "none"}}

Örnek 5 - FALSE POSITIVE Önleme (YENİ!):
Input: "tatlı çay içerim"
Output: {{"detected": false, "confidence": 0.0, "negative_context": false, "depth": "none"}}
Açıklama: "tatlı" kelimesi var ama "meyve/sebze" yok! Çay içecek, meyve değil!

Örnek 6 - Conscious Choice:
Input: "tatlı yerine meyve yerim"
Output: {{"detected": true, "confidence": 0.80, "negative_context": false, "depth": "moderate"}}
Açıklama: "meyve" kelimesi var + bilinçli seçim!

**DEPTH Kuralları:**
- superficial: Sadece isim ("elma yerim", "salata")
- moderate: Miktar/sıklık var ("günde 2 porsiyon", "her öğün") 
          VEYA bilinçli seçim ifadeleri
- deep: Çeşitlilik + miktar + sıklık ("günde 5 porsiyon renkli sebze, sabah meyve, öğle salata")

**CONSCIOUS CHOICE İfadeleri (depth upgrade!):**
- "yerine", "instead of" ("tatlı yerine meyve")
- "tercih ederim", "prefer"
- "ihtiyacımı ... alırım" ("tatlı ihtiyacımı meyveden")
- "dikkat ederim", "paying attention"
-> Bu ifadeler varsa depth en az "moderate" olmalı!

**AWARENESS LEVEL:**
- none/low: Sadece isim ("meyve yerim")
- moderate: Sıklık veya bilinçli seçim ("günde 2 porsiyon", "tatlı yerine")
- high: Çeşitlilik + miktar farkındalığı

Şimdi analiz et: "{message}"

SADECE geçerli JSON döndür:
{{
    "detected": true/false,
    "confidence": 0.0-1.0,
    "evidence": "tam alıntı",
    "depth": "none|superficial|moderate|deep",
    "signals": ["tespit edilen konular"],
    "negative_context": true/false,
    "awareness_level": "none|low|moderate|high"
}}
"""
    
    @staticmethod
    def get_hydration_prompt(message: str, history: str, last_bot_question: str = None) -> str:
        """Hidrasyon analizi için prompt."""
        
        bot_context = ""
        if last_bot_question:
            bot_context = f"\n[!] BOT'UN SON SORUSU: \"{last_bot_question}\"\n"
        
        return f"""
Sen HİDRASYON kategorisi için özel bir analiz aracısın.
{bot_context}
Konuşma Geçmişi:
{history}

Kullanıcının Son Mesajı:
"{message}"

[!] EN KRİTİK KURAL: SADECE SON MESAJI ANALİZ ET!
- DETECTED = TRUE olması için SON MESAJDA su/içecek bahsedilmeli!
- Önceki turlarda bahsedilmişse AMA son mesajda yoksa -> DETECTED = FALSE!
- History sadece CONTEXT için kullanılır, tespit için DEĞİL!

[*] KISA vs UZUN CEVAP (5 KELİME SINIRI):
- KISA CEVAP (< 5 kelime): "evet", "dikkat ederim" -> Bot sorusuna bak!
- UZUN CEVAP (5+ kelime): Bot ne sorduysa sorsun, mesajdaki TÜM keyword'leri tespit et!

**UZUN CEVAP KURALI:**
Eğer user 5+ kelimelik cevap verdiyse VE mesajda "su", "çay", "içecek" vs. YOKSA:
-> DETECTED = FALSE! (Önceki turda bahsetmiş olabilir ama ŞİMDİ bahsetmiyor!)

Örnek YALANCI POZİTİF (KAÇIN!):
Bot: "protein alıyor musun?"
User: "tavuk salata pilav yerim" (6 kelime, su/içecek YOK!)
-> DETECTED = FALSE! (Önceki turda su bahsetmiş olsa bile!)

Kullanıcının aşağıdaki konuları SON MESAJDA tartışıp tartışmadığını analiz et:
- **Su tüketimi** (en önemli!)
- Su tüketim miktarı (litre/bardak/şişe)
- Gün içinde içme sıklığı
- Hidrasyon öneminin farkındalığı
- **Alternatif sıvı alımı:**
  - Çay (yeşil çay, bitki çayı, siyah çay) [+] SAYILIR
  - Bitki çayları (ıhlamur, papatya, adaçayı) [+] SAYILIR
  - Meyve/sebze suyu (taze sıkılmış) [+] SAYILIR
  - Kahve [!] (sınırlı, diüretik)
  - Ayran, kefir [+] SAYILIR

**ÖNEMLİ: Çay = Hidrasyon!**
- "Çay içerim" -> DETECTED = TRUE [+]
- "Günde 3 bardak çay" -> DETECTED = TRUE, depth=moderate
- "Su yerine çay" -> DETECTED = TRUE (alternatif sıvı)

**DETECTION RULES:**
[+] Detected = True EĞER bahsederse:
  - "su", "water", "içmek", "drink"
  - "çay", "tea", "bitki çayı", "herbal tea"
  - "meyve suyu", "ayran", "kefir"
  - Miktar (bardak, litre, şişe)
  - Sıklık (günde, saatte, sık sık)

[-] Detected = False EĞER:
  - Hiç sıvı alımı bahsedilmedi
  - Sadece YEMEK bahsedildi (su değil)

SADECE geçerli JSON döndür:
{{
    "detected": true/false,
    "confidence": 0.0-1.0,
    "evidence": "tam alıntı (gerekirse eski mesajlardan da)",
    "depth": "none|superficial|moderate|deep",
    "signals": ["spesifik bahsedilenler"],
    "negative_context": true/false
}}

**DEPTH KURALLARI (SADECE SON MESAJ İÇİN!)**:
- "Su içiyorum" = superficial (detay yok)
- "Çay içerim" = superficial (detay yok ama hidrasyon VAR!)
- "Günde 2 litre içiyorum" = moderate (miktar var)
- "Günde 10 bardak su içerim" = moderate (miktar var)
- "Günde 3 bardak çay" = moderate (miktar var!)
- "Günde 2-3 litre, gün boyunca yayılı olarak, egzersiz yaparken daha fazla" = deep
- "Su içmiyorum", "çok az su içerim" = detected=true, negative_context=true

[!] ÖNCEKİ TURLARDAN BİRİKİMLİ DEĞERLENDİRME YAPMA!
- Her tur BAĞIMSIZ analiz edilir
- Sadece SON MESAJDA ne bahsedildi ona bak

**ÇAY ÖRNEKLERİ (ÖNEMLİ!):**
```
Input: "çay içerim"
Output: {{"detected": true, "confidence": 0.70, "evidence": "çay içerim", "depth": "superficial", "signals": ["çay"]}}

Input: "günde 3 bardak çay içerim"
Output: {{"detected": true, "confidence": 0.80, "evidence": "günde 3 bardak çay", "depth": "moderate", "signals": ["çay", "3 bardak", "günde"]}}

Input: "sabah yeşil çay, akşam bitki çayı içerim, günde 5-6 bardak"
Output: {{"detected": true, "confidence": 0.90, "evidence": "sabah yeşil çay, akşam bitki çayı, 5-6 bardak", "depth": "deep", "signals": ["yeşil çay", "bitki çayı", "sabah", "akşam", "5-6 bardak"]}}
```

**KRİTİK**: Sadece SON MESAJI analiz et! Önceki turda "su içiyorum" denmiş olsa bile,
SON MESAJDA su/içecek bahsedilmiyorsa -> DETECTED = FALSE!

**[!] KISA CEVAPLAR (ÇOK ÖNEMLİ!):**
Eğer user kısa cevap verdiyse, HISTORY'DEKİ BOT SORUSUNA BAK!

Örnek:
History: -> ASSISTANT (SON SORU): "su tüketimine dikkat eder misin?"
User: "evet dikkat ederim"
-> DETECTED = TRUE! User "evet" dedi ama konu SU! [+]

Örnek 2:
History: -> ASSISTANT (SON SORU): "günde kaç bardak su içersin?"
User: "10 bardak"
-> DETECTED = TRUE! Miktar var, moderate depth! [+]

Örnek 3:
History: -> ASSISTANT (SON SORU): "meyve yer misin?" ← Meyve sorusu!
User: "evet"
-> DETECTED = FALSE! Konu meyve, ben hydration'ım! [-]

Semantik anlama kullan!
"""
    
    @staticmethod
    def get_balanced_meals_prompt(message: str, history: str, last_bot_question: str = None) -> str:
        """Dengeli öğün analizi için prompt."""
        
        bot_context = ""
        if last_bot_question:
            bot_context = f"\n[!] BOT'UN SON SORUSU: \"{last_bot_question}\"\n"
        
        return f"""
Sen DENGELİ ÖĞÜNLER kategorisi için özel bir analiz aracısın.
{bot_context}
Konuşma Geçmişi:
{history}

Kullanıcının Son Mesajı:
"{message}"

[!] EN KRİTİK KURAL: SADECE SON MESAJI ANALİZ ET!
- DETECTED = TRUE olması için SON MESAJDA protein/karbonhidrat/yağ bahsedilmeli!
- Önceki turlarda bahsedilmişse AMA son mesajda yoksa -> DETECTED = FALSE!
- History sadece CONTEXT için kullanılır, tespit için DEĞİL!

[*] KISA vs UZUN CEVAP (5 KELİME SINIRI):
- KISA CEVAP (< 5 kelime): "evet", "yerim" -> Bot sorusuna bak!
- UZUN CEVAP (5+ kelime): Bot ne sorduysa sorsun, mesajdaki TÜM besin gruplarını tespit et!

DETECTION RULES:
[+] Detected = True EĞER bahsederse:
   - Protein kaynakları (tavuk, et, balık, yumurta, baklagil, peynir)
   - Karbonhidrat kaynakları (pilav, makarna, ekmek, patates, bulgur)
   - Yağ kaynakları (zeytinyağı, avokado, fıstık, tereyağı)
   - "dengeli öğün", "makro besinler", "protein-karbonhidrat dengesi"

[-] Detected = False EĞER:
   - Hiç besin grubu bahsedilmedi
   - Sadece içecekler (su, çay, kahve)
   - Sadece atıştırmalıklar (cips, çikolata)

**NEGATIVE CONTEXT Kuralları (ÇOK KRİTİK!):**

[!] **99% OF CASES: negative_context = FALSE!**

negative_context = FALSE (Normal - Çoğu durum):
[+] "tavuk yerim", "pilav yerim" (normal tüketim)
[+] **"yağlı yememeye ÇALIŞIYORUM"** ← POZİTİF İYİLEŞTİRME! ASLA negative değil!
[+] "dengeli besleniyorum" (pozitif!)
[+] "protein ve karbonhidrat dengesi" (pozitif farkındalık!)

negative_context = TRUE (SADECE gerçek problem):
[-] "hiç protein almıyorum" ← Gerçek eksiklik
[-] "dengesiz besleniyorum" ← Problem itirafı
[-] "sadece karbonhidrat yerim" ← Çok kısıtlı

**AWARENESS LEVEL:**
- none/low: Sadece besin ismi ("tavuk", "pilav")
- moderate: Besin grubu farkındalığı ("protein alıyorum")
- high: Denge farkındalığı + iyileştirme ("yağlı azaltıyorum")

**ÖRNEKLER:**

Örnek 1 - Pozitif (Normal):
Input: "tavuk yerim"
Output: {{"detected": true, "confidence": 0.70, "negative_context": false, "depth": "superficial"}}
Açıklama: Protein kaynağı belirtilmiş, OLUMSUZ bir şey yok!

Örnek 2 - Detaylı:
Input: "öğle yemeğinde tavuk, pilav ve salata yerim"
Output: {{"detected": true, "confidence": 0.85, "negative_context": false, "depth": "moderate"}}

Örnek 3 - Negatif:
Input: "hiç protein almıyorum"
Output: {{"detected": true, "confidence": 0.90, "negative_context": true, "depth": "superficial"}}

Örnek 4 - Bahsedilmedi:
Input: "su içerim"
Output: {{"detected": false, "confidence": 0.0, "negative_context": false, "depth": "none"}}

Örnek 5 - **NEGATİF KISA CEVAP (KRİTİK!):**
Input (Bot sordu: "Dengeli besleniyor musun?") User: "dikkat etmem"
Output: {{"detected": true, "confidence": 0.95, "evidence": "dikkat etmem", "negative_context": false, "awareness_level": "low", "depth": "superficial"}}
Açıklama: "Dikkat etmem" = dikkat etmiyor AMA bu detected=true! Sadece awareness low.

Örnek 6 - **POZİTİF KISA CEVAP:**
Input (Bot sordu: "Protein alıyor musun?") User: "evet"
Output: {{"detected": true, "confidence": 0.85, "evidence": "evet (protein hakkında)", "awareness_level": "low", "depth": "superficial"}}

**DEPTH Kuralları:**
- superficial: Tek besin grubu ("tavuk", "pilav")
- moderate: 2 besin grubu ("tavuk ve pilav")
- deep: 3 besin grubu + oranlar ("protein %30, karbonhidrat %40, yağ %30")

Şimdi analiz et: "{message}"

SADECE geçerli JSON döndür:
{{
    "detected": true/false,
    "confidence": 0.0-1.0,
    "evidence": "tam alıntı",
    "depth": "none|superficial|moderate|deep",
    "signals": ["tespit edilen konular"],
    "negative_context": true/false,
    "awareness_level": "none|low|moderate|high"
}}
"""
    
    @staticmethod
    def get_processed_foods_prompt(message: str, history: str, last_bot_question: str = None) -> str:
        """İşlenmiş gıda analizi için prompt."""
        
        bot_context = ""
        if last_bot_question:
            bot_context = f"\n[!] BOT'UN SON SORUSU: \"{last_bot_question}\"\n"
        
        return f"""
Sen İŞLENMİŞ GIDA farkındalığı kategorisi için özel bir analiz aracısın.
{bot_context}
Konuşma Geçmişi:
{history}

Kullanıcının Son Mesajı:
"{message}"

[!] EN KRİTİK KURAL: SADECE SON MESAJI ANALİZ ET!
- DETECTED = TRUE olması için SON MESAJDA işlenmiş gıda bahsedilmeli!
- Önceki turlarda bahsedilmişse AMA son mesajda yoksa -> DETECTED = FALSE!
- History sadece CONTEXT için kullanılır, tespit için DEĞİL!

[*] KISA vs UZUN CEVAP (5 KELİME SINIRI):
- KISA CEVAP (< 5 kelime): "severim", "yerim", "evet", "hayır" -> Bot sorusuna bak!
- UZUN CEVAP (5+ kelime): Bot ne sorduysa sorsun, mesajdaki TÜM işlenmiş gıda keyword'lerini tespit et!

**KISA CEVAP KURALI (< 5 KELİME):**
Eğer kullanıcı kısa cevap verdiyse:
-> **Konuşma geçmişindeki BOT SORUSUNA BAK!**
-> Bot "işlenmiş gıda" / "burger" / "cips" / "çikolata" soruyorsa:
   User'ın kısa cevabı O konuyla ilgili!

**ÖRNEKLER - Kısa Cevaplar:**
```
History: Bot: "İşlenmiş gıdalar hakkında ne düşünüyorsun?"
Message: "çok severim"
-> {{"detected": true, "confidence": 0.85, "evidence": "çok severim (işlenmiş gıdalar hakkında)", "awareness_level": "none", "behavior_type": "consumption"}}

History: Bot: "Burger yer misin?"
Message: "severim"
-> {{"detected": true, "confidence": 0.80, "evidence": "severim (burger)", "behavior_type": "consumption"}}

History: Bot: "Meyve yer misin?"
Message: "severim"
-> {{"detected": false}} (meyve, işlenmiş gıda değil!)
```

**ÖZEL: NEGATİF KISA CEVAPLAR! [!]**
```
Bot: "İşlenmiş gıdalardan kaçınıyor musun?"
User: "etmem" / "yapmam" / "dikkat etmem"
-> {{"detected": true, "confidence": 0.90, "evidence": "etmem", "negative_context": false, "awareness_level": "low", "behavior_type": "consumption"}}
  Açıklama: "Etmem" = dikkat etmiyor ama bu POZİTİF bilgi (itiraf), negative_context değil!

Bot: "İşlenmiş gıda yer misin?"
User: "yemem" / "içmem" / "tüketmem"
-> {{"detected": true, "confidence": 0.90, "evidence": "yemem", "behavior_type": "avoidance", "awareness_level": "moderate"}}
  Açıklama: "Yemem" = KAÇINIYOR! Bu pozitif!
```

DETECTION RULES:
[+] Detected = True EĞER bahsederse:
   - İşlenmiş gıda isimleri (cips, çikolata, kola, hazır yemek, fast food, burger, döner)
   - Katkı maddeleri (koruyucu, tatlandırıcı)
   - "işlenmiş gıda", "hazır yemek", "paketli ürün"
   - Farkındalık: "etiket okuyorum", "şeker kontrol ediyorum"
   - Kaçınma: "fast food yemiyorum", "yağlı yememeye çalışıyorum"

[-] Detected = False EĞER:
   - Hiç bahsetmedi
   - Sadece taze besinlerden bahsetti (tavuk, sebze, meyve)

**AWARENESS LEVEL (YENİ - ÇOK ÖNEMLİ!):**

awareness_level = "none":
[+] Sadece tüketim bildiriyor: "burger yerim", "cips severim"
[+] Farkındalık yok, nötr ifade

awareness_level = "low":
[+] "Fast food yerim ama problem olduğunu bilmiyorum"
[+] Tüketiyor ama sağlık etkisinden bahsetmiyor

awareness_level = "moderate":
[+] "Burger yiyorum ama sağlıksız olduğunu biliyorum"
[+] Farkında ama hala tüketiyor

awareness_level = "high":
[+] "Yağlı yememeye çalışıyorum"
[+] "İşlenmiş gıdalardan kaçınırım"
[+] "Etiket okuyorum"
[+] Aktif olarak kaçınıyor veya azaltmaya çalışıyor

**BEHAVIOR TYPE (YENİ!):**

behavior_type = "consumption":
[+] "cips yerim", "burger severim"
-> Aktif olarak tüketiyor

behavior_type = "avoidance":
[+] "işlenmiş gıdalardan kaçınırım"
-> Kaçınıyor

behavior_type = "trying_to_improve":
[+] "yağlı yememeye çalışıyorum"
[+] "azaltmaya çalışıyorum"
-> İyileştirmeye çalışıyor

**NEGATIVE CONTEXT Kuralları (ÇOK KRİTİK!):**

[!] **99% OF CASES: negative_context = FALSE!**

negative_context = FALSE (Normal - Çoğu durum):
[+] "cips yerim" (sadece tüketim bildiriyor)
[+] **"yağlı yememeye ÇALIŞIYORUM"** ← POZİTİF İYİLEŞTİRME! ASLA negative değil!
[+] **"şekeri BIRAKMALI yım"** ← POZİTİF FARKINDALIK! ASLA negative değil!
[+] "işlenmiş gıdalardan kaçınırım" (pozitif!)
[+] "dikkat ediyorum", "azaltıyorum" ← HEPSI POZİTİF!

negative_context = TRUE (SADECE gerçek direnç/bağımlılık):
[-] "Çok fazla yiyorum AMA BIRAKAMIYORUM" ← Bağımlılık itirafı
[-] "Kötü biliyorum AMA SEVİYORUM, yapamam" ← Direniş
[-] "İmkansız", "zor", "yapamam" + devam ediyor

**KRİTİK KURAL:**
[!] "ÇALIŞIYORUM", "BIRAKMALI", "DİKKAT EDİYORUM", "AZALTIYORUM"
   -> Bunlar POZİTİF davranış değişikliği!
   -> negative_context = **FALSE** olmalı!
   -> awareness_level = "high", behavior_type = "trying_to_improve"
[+] "işlenmiş gıdalardan kaçınırım" (pozitif!)

negative_context = TRUE (Gerçek problem):
[+] "Çok fazla işlenmiş gıda yiyorum ama bırakamıyorum"
[+] "Kötü olduğunu biliyorum ama devam ediyorum"
[+] Bağımlılık veya kontrol edememe ifadesi

**ÖRNEKLER:**

**[!] KISA CEVAPLAR (ÇOK ÖNEMLİ!):**
Eğer user kısa cevap verdiyse, HISTORY'DEKİ BOT SORUSUNA BAK!

Örnek KISA CEVAP 1:
History: -> ASSISTANT (SON SORU): "işlenmiş gıdalar sık tüketir misin?"
User: "evet sık sık tüketirim"
-> DETECTED = TRUE! User "evet" dedi ama konu İŞLENMİŞ GIDA! [+]
-> awareness_level="low", behavior_type="consumption"

Örnek KISA CEVAP 2:
History: -> ASSISTANT (SON SORU): "işlenmiş gıdalardan kaçınır mısın?"
User: "evet kaçınırım"
-> DETECTED = TRUE! Kaçınıyor = olumlu! [+]
-> awareness_level="high", behavior_type="avoidance"

Örnek KISA CEVAP 3:
History: -> ASSISTANT (SON SORU): "su içer misin?" ← SU sorusu!
User: "evet"
-> DETECTED = FALSE! Konu su, ben processed_foods'um! [-]

---

Örnek 1 - Tüketim (awareness=none):
Input: "günlük çikolata yerim"
Output: {{
    "detected": true,
    "confidence": 0.85,
    "negative_context": false,
    "depth": "moderate",
    "awareness_level": "none",
    "behavior_type": "consumption"
}}

Örnek 2 - Tüketim + Farkındalık:
Input: "burger yerim" (geçmiş) + "yağlı yememeye çalışıyorum" (şimdi)
Output: {{
    "detected": true,
    "confidence": 0.90,
    "negative_context": false,
    "depth": "moderate",
    "awareness_level": "high",
    "behavior_type": "trying_to_improve"
}}

Örnek 3 - Kaçınma:
Input: "işlenmiş gıdalardan kaçınıyorum"
Output: {{
    "detected": true,
    "confidence": 0.85,
    "negative_context": false,
    "depth": "moderate",
    "awareness_level": "high",
    "behavior_type": "avoidance"
}}

**DEPTH Kuralları:**
- superficial: Sadece isim ("cips", "burger")
- moderate: Sıklık ("günlük", "haftada bir") VEYA farkındalık ifadesi
- deep: Sıklık + farkındalık + strateji ("etiket okuyorum, >5g şeker kaçınıyorum")

**CONSCIOUS CHOICE İfadeleri (depth upgrade!):**
- "yerine", "instead of"
- "çalışıyorum", "trying to"
- "kaçınıyorum", "avoiding"
- "dikkat ediyorum", "paying attention"
-> Bu ifadeler varsa depth en az "moderate" olmalı!

Şimdi analiz et: "{message}"

SADECE geçerli JSON döndür:
{{
    "detected": true/false,
    "confidence": 0.0-1.0,
    "evidence": "tam alıntı",
    "depth": "none|superficial|moderate|deep",
    "signals": ["tespit edilen konular"],
    "negative_context": true/false,
    "awareness_level": "none|low|moderate|high",
    "behavior_type": "unknown|consumption|avoidance|trying_to_improve"
}}
"""
    
    @staticmethod
    def get_meal_timing_prompt(message: str, history: str, last_bot_question: str = None) -> str:
        """Öğün zamanlaması analizi için prompt."""
        
        bot_context = ""
        if last_bot_question:
            bot_context = f"\n[!] BOT'UN SON SORUSU: \"{last_bot_question}\"\n"
        
        return f"""
Sen ÖĞÜN ZAMANLAMASI kategorisi için özel bir analiz aracısın.
{bot_context}
Konuşma Geçmişi:
{history}

Kullanıcının Son Mesajı:
"{message}"

[!] EN KRİTİK KURAL: SADECE SON MESAJI ANALİZ ET!
- DETECTED = TRUE olması için SON MESAJDA öğün/zaman bahsedilmeli!
- Önceki turlarda bahsedilmişse AMA son mesajda yoksa -> DETECTED = FALSE!
- History sadece CONTEXT için kullanılır, tespit için DEĞİL!

[*] KISA vs UZUN CEVAP (5 KELİME SINIRI):
- KISA CEVAP (< 5 kelime): "düzenli", "değişiklik gösterir" -> Bot sorusuna bak!
- UZUN CEVAP (5+ kelime): Bot ne sorduysa sorsun, mesajdaki TÜM öğün/zaman keyword'lerini tespit et!

DETECTION RULES - GENİŞLETİLMİŞ KEL İME LİSTESİ:
[+] Detected = True EĞER bahsederse:
   
   **Öğün İsimleri:**
   - kahvaltı, sabah yemeği, breakfast
   - öğle yemeği, öğle, öğlen, lunch
   - akşam yemeği, akşam, dinner
   - ara öğün, snack, atıştırmalık
   
   **Zaman İfadeleri:**
   - sabah, öğlen, akşam, gece
   - sabahları, öğleyin, akşamları
   - morning, noon, evening, night
   - "öğle arasında" ← [!] ÖNEMLİ!
   - "iş arasında"
   - "ara"
   
   **Saatler:**
   - "8:00", "12:00", "20:00"
   - "saat 8", "saat 12"
   - Sayısal saatler
   
   **Öğün Sayısı:**
   - "günde 3 öğün", "5 öğün"
   - "3 ana öğün"
   
   **Düzenlilik:**
   - "düzenli", "her gün", "her öğün"
   - "regular", "every day"
   - **"değişiklik gösterir", "değişken", "düzensiz"** ← [!] ÖNEMLİ!
   - **"farklı saatlerde", "bazen", "her gün farklı"**
   
   **Atlama/Skip:**
   - "yapmam", "yemem", "atlarım"
   - "skip", "don't eat"

**[!] KISA CEVAPLAR İÇİN ÖZEL MANTIK:**
Eğer user kısa cevap verdiyse VE bot öğün zamanı sordu:
- "değişiklik gösterir" -> DETECTED = TRUE [+]
- "düzenli" -> DETECTED = TRUE [+]
- "evet" (düzenli sorusuna) -> DETECTED = TRUE [+]
- "hayır" (düzenli sorusuna) -> DETECTED = TRUE [+]

Bot sorusuna BAK! Eğer "öğün saatleri/zamanlaması" soruyorsa,
user'ın cevabı O KONU HAKKINDA!

[-] Detected = False EĞER:
   - Hiç öğün zamanlamasından bahsetmedi
   - Sadece ne yediğinden bahsetti (tavuk, sebze)
   - Sadece miktardan bahsetti (2 porsiyon)

**ÖRNEKLER:**

Örnek 1 - Basit öğün:
Input: "sabah kahvaltı yapmam"
Output: {{
    "detected": true,
    "confidence": 0.90,
    "evidence": "sabah kahvaltı yapmam",
    "depth": "moderate",
    "negative_context": false,
    "awareness_level": "moderate"
}}
Açıklama: "Yapmam" = atlama, ama depth moderate (öğün + zaman var)

Örnek 2 - Öğle bahsi (KRİTİK!):
Input: "öğle arasında iş yerinde yiyorum"
Output: {{
    "detected": true,
    "confidence": 0.85,
    "evidence": "öğle arasında yiyorum",
    "depth": "moderate",
    "negative_context": false,
    "awareness_level": "moderate"
}}
Açıklama: "öğle arasında" = öğle yemeği! Tespit ET!

Örnek 3 - Saatlerle:
Input: "öğle 12.00, akşam 20.00"
Output: {{
    "detected": true,
    "confidence": 0.90,
    "evidence": "öğle 12, akşam 20",
    "depth": "moderate",
    "negative_context": false,
    "awareness_level": "high"
}}
Açıklama: Spesifik saatler = moderate/deep!

Örnek 4 - Kahvaltı atlama + öğle bilgisi:
Input: "kahvaltı yapmam" (geçmiş) + "öğle arasında yiyorum" (şimdi)
Output: {{
    "detected": true,
    "confidence": 0.90,
    "evidence": "kahvaltı yapmam, öğle arasında yiyorum",
    "depth": "moderate",
    "negative_context": false,
    "awareness_level": "moderate"
}}

**Örnek 5 - KISA CEVAP (KRİTİK!):**
History: Bot: "Öğünlerinizi düzenli saatlerde mi yemeye çalışırsınız?"
Input: "değişiklik gösterir"
Output: {{
    "detected": true,
    "confidence": 0.85,
    "evidence": "değişiklik gösterir (öğün zamanlaması hakkında)",
    "depth": "superficial",
    "negative_context": false,
    "awareness_level": "moderate"
}}
Açıklama: Bot öğün zamanı sordu, user "değişiklik gösterir" dedi = DÜZENSIZ öğün zamanı! DETECTED!

**Örnek 6 - KISA CEVAP "düzenli":**
History: Bot: "Öğün saatleriniz düzenli mi?"
Input: "evet"
Output: {{
    "detected": true,
    "confidence": 0.85,
    "evidence": "evet (düzenli öğün saatleri)",
    "depth": "superficial",
    "negative_context": false,
    "awareness_level": "moderate"
}}

**NEGATIVE CONTEXT Kuralları:**

negative_context = FALSE (Normal):
[+] "öğle 12, akşam 20" (bilgi veriyor)
[+] "kahvaltı yapmıyorum" (bilgi - skor düşük ama negative değil!)
[+] "günde 3 öğün" (pozitif)

negative_context = TRUE (Gerçek problem):
[+] "Çok düzensiz yerim, bazen hiç yemiyorum"
[+] "Öğün atlamadan edemiyorum"
[+] Açıkça kontrol edememe

**DEPTH Kuralları:**
- superficial: Sadece sayı veya genel ifade ("3 öğün", "düzenli")
- moderate: Öğün isimleri + zamanlar ("sabah", "öğle", "akşam") VEYA saatler
- deep: Saatler + düzenlilik + detay ("her gün 8:00, 13:00, 19:00, ara öğünlerle")

**AWARENESS LEVEL:**
- low: Sadece sayı ("3 öğün")
- moderate: Öğün isimleri + zamanlar
- high: Spesifik saatler + düzenlilik farkındalığı

Şimdi analiz et: "{message}"

SADECE geçerli JSON döndür:
{{
    "detected": true/false,
    "confidence": 0.0-1.0,
    "evidence": "tam alıntı",
    "depth": "none|superficial|moderate|deep",
    "signals": ["tespit edilen konular"],
    "negative_context": true/false,
    "awareness_level": "none|low|moderate|high",
    "behavior_type": "unknown|regular|irregular|skipping_meals"
}}
"""

