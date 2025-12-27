from django.db import models
import uuid


class Conversation(models.Model):
    """
    Konuşma oturumu model sınıfı.
    Her kullanıcı etkileşimi için bir konuşma kaydı tutulur.
    """
    
    STATUS_CHOICES = [
        ('active', 'Aktif'),
        ('completed', 'Tamamlandı'),
    ]
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name='Konuşma ID'
    )
    session_id = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Oturum ID'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active',
        verbose_name='Durum'
    )
    current_turn = models.IntegerField(
        default=0,
        verbose_name='Mevcut Tur'
    )
    final_score = models.IntegerField(
        null=True,
        blank=True,
        verbose_name='Final Puanı'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Oluşturulma Tarihi'
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Tamamlanma Tarihi'
    )
    
    class Meta:
        db_table = 'conversations'
        verbose_name = 'Konuşma'
        verbose_name_plural = 'Konuşmalar'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Konuşma {self.session_id} - {self.status}"


class Message(models.Model):
    """
    Konuşma mesajları model sınıfı.
    Her mesaj bir konuşmaya bağlıdır.
    """
    
    ROLE_CHOICES = [
        ('user', 'Kullanıcı'),
        ('assistant', 'Asistan'),
    ]
    
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Konuşma'
    )
    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        verbose_name='Rol'
    )
    content = models.TextField(
        verbose_name='İçerik'
    )
    mcp_analysis = models.JSONField(
        null=True,
        blank=True,
        verbose_name='MCP Analiz Sonucu'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Oluşturulma Tarihi'
    )
    
    class Meta:
        db_table = 'messages'
        verbose_name = 'Mesaj'
        verbose_name_plural = 'Mesajlar'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['conversation', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.role}: {self.content[:50]}..."


class CategoryScore(models.Model):
    """
    Kategori puanları model sınıfı.
    Her konuşma için 5 kategori puanı saklanır.
    """
    
    CATEGORY_CHOICES = [
        ('fruits_vegetables', 'Meyve ve Sebzeler'),
        ('hydration', 'Hidrasyon'),
        ('balanced_meals', 'Dengeli Öğünler'),
        ('processed_foods', 'İşlenmiş Gıdalar'),
        ('meal_timing', 'Öğün Zamanlaması'),
    ]
    
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='scores',
        verbose_name='Konuşma'
    )
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        verbose_name='Kategori'
    )
    score = models.IntegerField(
        verbose_name='Puan'
    )
    evidence = models.TextField(
        blank=True,
        verbose_name='Kanıt'
    )
    confidence = models.FloatField(
        default=0.0,
        verbose_name='Güven Skoru'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Oluşturulma Tarihi'
    )
    
    class Meta:
        db_table = 'category_scores'
        verbose_name = 'Kategori Puanı'
        verbose_name_plural = 'Kategori Puanları'
        unique_together = ['conversation', 'category']
        indexes = [
            models.Index(fields=['conversation', 'category']),
        ]
    
    def __str__(self):
        return f"{self.get_category_display()}: {self.score}"

