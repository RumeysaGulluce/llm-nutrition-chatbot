#!/bin/bash

echo "PostgreSQL bağlantısı bekleniyor..."
while ! nc -z db 5432; do
  sleep 0.1
done
echo "PostgreSQL hazır!"

echo "Redis bağlantısı bekleniyor..."
while ! nc -z redis 6379; do
  sleep 0.1
done
echo "Redis hazır!"

echo "Veritabanı migration'ları çalıştırılıyor..."
python manage.py makemigrations
python manage.py migrate

echo "Superuser oluşturuluyor (opsiyonel)..."
python manage.py createsuperuser --noinput || true

echo "Sunucu başlatılıyor..."
exec "$@"

