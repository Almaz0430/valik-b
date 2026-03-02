## 🚀 Быстрый старт

### Вариант 1: Docker (рекомендуется)

```bash
# 1. Настройка переменных окружения
cp .env_example .env
# Отредактируйте .env файл

# 2. Запуск базовых сервисов
docker-compose up -d postgres redis web

# 3. Проверка работоспособности
curl http://localhost:8000/swagger/
```

### Вариант 2: Локальный запуск

```bash
# 1. Запуск основного проекта
./run_local.sh

# 2. Запуск Telegram ботов (в отдельном терминале)
./run_telegram_bots.sh
```

## 📋 Структура проекта

```
valik-b/
├── zipzag_back/          # Django проект
├── buyer/               # Приложение клиентов
├── vendor/              # Приложение поставщиков  
├── product/             # Приложение товаров
├── sell/                # Приложение продаж
├── telegram_bot/        # Telegram боты
├── aws_storage/         # AWS S3 интеграция
├── docker-compose.yml    # Docker конфигурация
├── Dockerfile          # Docker образ
├── run_local.sh       # Локальный запуск
└── requirements.txt    # Python зависимости
```

## 🤖 Telegram Боты

Проект включает 3 Telegram бота:

### Клиентский бот
- Отслеживание заказов
- Просмотр профиля
- Уведомления о статусе

### Бот менеджеров
- Управление заказами
- Изменение статусов
- Фильтрация по статусам

### Бот поставщиков
- Управление позициями
- Обновление статусов товаров
- Уведомления о новых заказах

## 🔗 API Эндпоинты

### Легаси эндпоинты (обратная совместимость)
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

### Документация
- **Swagger**: `http://localhost:8000/swagger/`
- **ReDoc**: `http://localhost:8000/redoc/`
- **Admin**: `http://localhost:8000/admin/`

## 🐳 Docker Команды

```bash
# Запуск всех сервисов
docker-compose up -d

# Запуск с Telegram ботами
docker-compose --profile telegram up -d

# Просмотр логов
docker-compose logs -f web

# Остановка
docker-compose down

# Пересборка
docker-compose build --no-cache
```

## 🛠️ Локальные скрипты

```bash
# Полный запуск проекта
./run_local.sh

# Запуск Telegram ботов
./run_telegram_bots.sh

# Остановка Telegram ботов
./stop_telegram_bots.sh
```

## 📊 Тестирование

```bash
# Запуск тестов
docker-compose exec web python manage.py test

# Тестирование API
curl -X GET http://localhost:8000/api/products/
curl -X POST http://localhost:8000/aws/upload -F "file=@test.txt"
```

## ⚙️ Настройка

### Обязательные переменные окружения:

```env
# Django
DJANGO_SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# База данных
DB_HOST=localhost
DB_NAME=valik
DB_USER=postgres
DB_PASSWORD=your_password
DB_PORT=5432

# Telegram боты (опционально)
TELEGRAM_CLIENT_BOT_TOKEN=client_bot_token
TELEGRAM_MANAGER_BOT_TOKEN=manager_bot_token
TELEGRAM_SUPPLIER_BOT_TOKEN=supplier_bot_token

# AWS S3 (опционально)
AWS_ACCESS_KEY_ID=your_aws_key
AWS_SECRET_ACCESS_KEY=your_aws_secret
AWS_REGION=eu-central-1
S3_BUCKET_NAME=your_bucket
```

## 📚 Документация

- [Интеграция Django бэкенда](./README_INTEGRATION.md)
- [Docker руководство](./DOCKER_GUIDE.md)
- [Telegram боты](./README_TELEGRAM.md)

## 🔧 Разработка

### Структура приложений

- **buyer** - Регистрация, авторизация, профили клиентов
- **vendor** - Управление поставщиками и сотрудниками
- **product** - Товары, категории, страны, города
- **sell** - Заказы, корзина, платежи, отчеты
- **telegram_bot** - 3 Telegram бота с авторизацией
- **aws_storage** - Загрузка файлов в S3

### Миграции

```bash
# Создание миграций
python manage.py makemigrations

# Применение миграций
python manage.py migrate

# Просмотр статуса миграций
python manage.py showmigrations
```

### Админ панель

```bash
# Создание суперпользователя
python manage.py createsuperuser

# Доступ к админ панели
http://localhost:8000/admin/
```

## 🚨 Особенности

### Обратная совместимость
- Все старые URL эндпоинты продолжают работать
- Фронтенд не требует изменений
- Плавный переход на новые эндпоинты

### Безопасность
- Django встроенная защита
- JWT аутентификация
- CORS настройки
- Валидация данных

### Масштабируемость
- PostgreSQL база данных
- Redis для кэширования
- Celery для фоновых задач
- Docker контейнеризация

## 🐛 Отладка

### Логи
```bash
# Docker логи
docker-compose logs -f web

# Логи Telegram ботов
docker-compose logs -f telegram_client
```

### Диагностика
```bash
# Статус контейнеров
docker-compose ps

# Вход в контейнер
docker-compose exec web bash
```