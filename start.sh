#!/bin/bash

# Renkli output için
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}[START] Healthy Eating Chatbot - Başlatılıyor...${NC}\n"

# 1. Docker kontrol
echo -e "${YELLOW}1. Docker kontrolü...${NC}"
if ! docker ps > /dev/null 2>&1; then
    echo -e "${RED}[X] Docker çalışmıyor!${NC}"
    echo -e "${YELLOW}Docker Desktop'ı açın:${NC}"
    echo "   macOS: open -a Docker"
    echo "   Veya: Spotlight (Cmd+Space) -> 'Docker' -> Enter"
    echo ""
    echo -e "${YELLOW}Docker açıldıktan sonra 30 saniye bekleyin, sonra bu script'i tekrar çalıştırın.${NC}"
    exit 1
fi
echo -e "${GREEN}[OK] Docker çalışıyor${NC}\n"

# 2. .env dosyası kontrol
echo -e "${YELLOW}2. Environment dosyası kontrolü...${NC}"
if [ ! -f .env ]; then
    echo -e "${YELLOW}[!]  .env dosyası bulunamadı, oluşturuluyor...${NC}"
    cp .env.example .env
    echo -e "${YELLOW}[!]  ÖNEMLI: .env dosyasını düzenleyip OpenAI API key'inizi ekleyin!${NC}"
    echo -e "${YELLOW}   Dosya yolu: $(pwd)/.env${NC}"
    echo ""
    read -p "API key'i eklediniz mi? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${RED}[X] Önce .env dosyasına API key ekleyin!${NC}"
        exit 1
    fi
fi
echo -e "${GREEN}[OK] .env dosyası mevcut${NC}\n"

# 3. Eski container'ları temizle
echo -e "${YELLOW}3. Eski container'lar temizleniyor...${NC}"
docker-compose down > /dev/null 2>&1
echo -e "${GREEN}[OK] Temizlendi${NC}\n"

# 4. Container'ları başlat
echo -e "${YELLOW}4. Container'lar başlatılıyor...${NC}"
echo -e "${YELLOW}   (İlk başlatma biraz uzun sürebilir, image'ları indiriyor...)${NC}\n"

docker-compose up -d

if [ $? -eq 0 ]; then
    echo -e "\n${GREEN}[OK] Container'lar başlatıldı!${NC}\n"
else
    echo -e "\n${RED}[X] Container başlatma hatası!${NC}"
    exit 1
fi

# 5. Servisleri bekle
echo -e "${YELLOW}5. Servisler hazırlanıyor...${NC}"
echo -e "${YELLOW}   MongoDB ve Redis başlatılıyor (30 saniye)...${NC}"

for i in {30..1}; do
    echo -ne "\r   Bekleniyor: ${i} saniye "
    sleep 1
done
echo -e "\n${GREEN}[OK] Servisler hazır${NC}\n"

# 6. Durum kontrolü
echo -e "${YELLOW}6. Servis durumları:${NC}"
docker-compose ps

echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}[SUCCESS] Chatbot başarıyla başlatıldı!${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${YELLOW} Servis URL'leri:${NC}"
echo "   API: http://localhost:8000/api/v1/"
echo "   Health: http://localhost:8000/api/v1/health"
echo "   MongoDB: localhost:27017"
echo "   Redis: localhost:6379"
echo ""
echo -e "${YELLOW} Test komutu:${NC}"
echo "   curl http://localhost:8000/api/v1/health"
echo ""
echo -e "${YELLOW}[INFO] Container loglarını görmek için:${NC}"
echo "   docker-compose logs -f"
echo ""
echo -e "${YELLOW} Durdurmak için:${NC}"
echo "   docker-compose down"
echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

