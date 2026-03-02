# Интеграция Django бэкенда в проект valik-b

## Структура проекта

```
valik-b/
├── zipzag_back/          # Основной Django проект
│   ├── settings.py       # Настройки Django
│   ├── urls.py          # URL маршрутизация
│   ├── legacy_urls.py   # Маппинг старых эндпоинтов
│   └── wsgi.py          # WSGI конфигурация
├── buyer/               # Приложение для клиентов
├── vendor/              # Приложение для поставщиков
├── product/             # Приложение для товаров
├── sell/                # Приложение для продаж
├── telegram_bot/        # Telegram боты
│   ├── bots/
│   │   ├── client_bot.py    # Бот для клиентов
│   │   ├── manager_bot.py   # Бот для менеджеров
│   │   └── supplier_bot.py  # Бот для поставщиков
│   └── models.py            # Модели Telegram сессий
├── aws_storage/         # AWS S3 интеграция
├── requirements.txt     # Python зависимости
└── .env_example        # Пример переменных окружения
```

## Основные компоненты

### 1. Django Backend
- **Django 5.1.4** с Django REST Framework
- **PostgreSQL** в качестве основной базы данных
- **JWT аутентификация** через SimpleJWT
- **Swagger документация** через drf-yasg

### 2. Telegram Боты (3 шт.)
- **Клиентский бот** - для отслеживания заказов
- **Бот менеджеров** - для управления заказами
- **Бот поставщиков** - для управления позициями

### 3. AWS S3 Интеграция
- Загрузка файлов в S3
- Генерация временных URL
- Совместимость со старыми эндпоинтами

### 4. URL Маппинг
- Сохранение совместимости с существующим фронтендом
- Новые Django эндпоинты
- Легаси маршруты для плавной миграции

## Установка и настройка

### 1. Установка зависимостей
```bash
# Создание виртуального окружения
python3 -m venv venv
source venv/bin/activate

# Установка зависимостей
pip install -r requirements.txt
```

### 2. Настройка переменных окружения
Скопируйте `.env_example` в `.env` и настройте:

```bash
cp .env_example .env
```

Обязательные переменные:
```env
# Django
DJANGO_SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,valik.kz

# База данных
DB_HOST=localhost
DB_NAME=valik
DB_USER=postgres
DB_PASSWORD=your_password
DB_PORT=5432

# Telegram боты
TELEGRAM_CLIENT_BOT_TOKEN=client_bot_token
TELEGRAM_MANAGER_BOT_TOKEN=manager_bot_token
TELEGRAM_SUPPLIER_BOT_TOKEN=supplier_bot_token

# AWS S3
AWS_ACCESS_KEY_ID=your_aws_key
AWS_SECRET_ACCESS_KEY=your_aws_secret
AWS_REGION=eu-central-1
S3_BUCKET_NAME=your_bucket
```

### 3. Настройка базы данных
```bash
# Создание миграций
python manage.py makemigrations

# Применение миграций
python manage.py migrate

# Создание суперпользователя
python manage.py createsuperuser
```

### 4. Запуск проекта
```bash
# Запуск Django сервера
python manage.py runserver 0.0.0.0:8000

# Запуск Telegram ботов (отдельные процессы)
python -m telegram_bot.bots.client_bot
python -m telegram_bot.bots.manager_bot
python -m telegram_bot.bots.supplier_bot
```

## API Эндпоинты

### Легаси эндпоинты (для совместимости)
- `/api/auth/*` → `/buyer/`
- `/api/products/*` → `/product/`
- `/api/orders/*` → `/sell/`
- `/api/supplier/*` → `/vendor/`
- `/api/aws/*` → `/aws/`

### Новые Django эндпоинты
- `/buyer/` - Управление клиентами
- `/vendor/` - Управление поставщиками
- `/product/` - Управление товарами
- `/sell/` - Управление продажами
- `/aws/` - AWS S3 операции

### Swagger документация
- `/swagger/` - Интерактивная документация
- `/redoc/` - Redoc документация

## Telegram Боты

### Клиентский бот
Команды:
- `/start` - Начало работы
- `/menu` - Главное меню
- `/orders` - Мои заказы
- `/profile` - Мой профиль
- `/logout` - Выход

### Бот менеджеров
Команды:
- `/start` - Начало работы
- `/menu` - Панель менеджера
- `/orders` - Все заказы
- `/status {id}` - Статус заказа
- `/logout` - Выход

### Бот поставщиков
Команды:
- `/start` - Начало работы
- `/menu` - Панель поставщика
- `/items` - Мои позиции
- `/logout` - Выход

## AWS S3 Интеграция

### Эндпоинты
- `POST /aws/upload` - Загрузка файла
- `GET /aws/get-file-url?key={file_key}` - Получение URL
- `GET /aws/get-presigned-url?key={file_key}` - Временный URL

### Пример использования
```bash
# Загрузка файла
curl -X POST http://localhost:8000/aws/upload \
  -F "file=@/path/to/file.jpg"

# Получение URL
curl "http://localhost:8000/aws/get-file-url?key=file-uuid.jpg"
```

## Миграция данных

Для миграции данных из старой Node.js системы:

1. Экспорт данных из PostgreSQL
2. Преобразование в формат Django моделей
3. Импорт через Django management команды

## Особенности интеграции

### Сохранение функционала
- Все существующие API эндпоинты доступны
- Telegram боты полностью перенесены
- AWS S3 интеграция сохранена
- Swagger документация обновлена

### Улучшения
- Более надежная Django ORM
- Улучшенная безопасность через Django
- Лучшая структура кода
- Масштабируемая архитектура

### Обратная совместимость
- Старые URL продолжают работать
- Фронтенд не требует изменений
- Плавный переход на новые эндпоинты

## Тестирование

### Запуск тестов
```bash
# Запуск всех тестов
python manage.py test

# Запуск тестов конкретного приложения
python manage.py test buyer
python manage.py test vendor
python manage.py test product
```

### Проверка API
```bash
# Проверка здоровья API
curl http://localhost:8000/api/

# Проверка Swagger
curl http://localhost:8000/swagger/
```

## Развертывание

### Production настройка
1. Установить `DEBUG=False`
2. Настроить `ALLOWED_HOSTS`
3. Использовать Gunicorn + Nginx
4. Настроить PostgreSQL
5. Настроить Redis для Celery

### Docker развертывание
```dockerfile
FROM python:3.11
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "zipzag_back.wsgi:application"]
```