#!/bin/bash

# Скрипт для локального запуска Django проекта

echo "🚀 Запуск Django проекта valik-b..."

# Проверка наличия .env файла
if [ ! -f .env ]; then
    echo "⚠️  .env файл не найден. Создание из .env_example..."
    cp .env_example .env
    echo "✅ .env файл создан. Пожалуйста, отредактируйте его при необходимости."
fi

# Проверка виртуального окружения
if [ ! -d "venv" ]; then
    echo "📦 Создание виртуального окружения..."
    python3 -m venv venv
fi

# Активация виртуального окружения
echo "🔧 Активация виртуального окружения..."
source venv/bin/activate

# Установка зависимостей
echo "📚 Установка зависимостей..."
pip install -r requirements.txt

# Проверка PostgreSQL
echo "🗄️  Проверка подключения к PostgreSQL..."
python -c "
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

try:
    conn = psycopg2.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        database=os.getenv('DB_NAME', 'valik'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD', '')
    )
    print('✅ PostgreSQL подключен успешно')
    conn.close()
except Exception as e:
    print(f'❌ Ошибка подключения к PostgreSQL: {e}')
    print('💡 Убедитесь что PostgreSQL запущен и доступен')
    exit(1)
"

# Применение миграций
echo "🔄 Применение миграций..."
python manage.py makemigrations
python manage.py migrate

# Создание суперпользователя (если нужно)
echo "👤 Проверка суперпользователя..."
python -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(is_superuser=True).exists():
    print('📝 Суперпользователь не найден. Создание...')
    from django.core.management import call_command
    call_command('createsuperuser', interactive=True)
else:
    print('✅ Суперпользователь существует')
"

# Запуск сервера
echo "🌐 Запуск Django сервера..."
echo "📋 Доступные URL:"
echo "   - API: http://localhost:8000/api/"
echo "   - Swagger: http://localhost:8000/swagger/"
echo "   - Admin: http://localhost:8000/admin/"
echo "   - AWS: http://localhost:8000/aws/"
echo ""
echo "⏹️  Для остановки нажмите Ctrl+C"
echo ""

python manage.py runserver 0.0.0.0:8000
