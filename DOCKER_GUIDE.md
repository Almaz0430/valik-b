# Docker руководство по запуску и тестированию

## Структура Docker окружения

- **postgres** - PostgreSQL база данных (порт 5433)
- **redis** - Redis для кэширования и Celery
- **web** - Django приложение (порт 8000)
- **telegram_client** - Клиентский бот (опционально)
- **telegram_manager** - Бот менеджеров (опционально)
- **telegram_supplier** - Бот поставщиков (опционально)

## Быстрый запуск

### 1. Настройка .env файла
```bash
# Скопировать шаблон
cp .env_example .env

# Отредактировать основные параметры:
nano .env
```

Обязательные параметры для локального запуска:
```env
DB_USER=postgres
DB_PASSWORD=12345
DB_NAME=valik
DJANGO_SECRET_KEY=django-insecure-some-secret-key
```

### 2. Запуск базовых сервисов
```bash
# Запуск только базы данных и веб-приложения
docker-compose up -d postgres redis web

# Просмотр логов
docker-compose logs -f web
```

### 3. Проверка работоспособности
```bash
# Проверка статуса контейнеров
docker-compose ps

# Проверка доступности API
curl http://localhost:8000/api/

# Проверка Swagger документации
curl http://localhost:8000/swagger/
```

## Запуск с Telegram ботами

### 1. Настройка токенов в .env
```env
TELEGRAM_CLIENT_BOT_TOKEN=ваш_токен_клиентского_бота
TELEGRAM_MANAGER_BOT_TOKEN=ваш_токен_бота_менеджеров
TELEGRAM_SUPPLIER_BOT_TOKEN=ваш_токен_бота_поставщиков
```

### 2. Запуск всех сервисов
```bash
# Запуск с Telegram ботами
docker-compose --profile telegram up -d

# Просмотр логов ботов
docker-compose logs -f telegram_client
docker-compose logs -f telegram_manager
docker-compose logs -f telegram_supplier
```

## Команды управления

### Основные команды
```bash
# Запуск всех сервисов
docker-compose up -d

# Запуск конкретных сервисов
docker-compose up -d postgres redis web

# Остановка всех сервисов
docker-compose down

# Остановка с удалением volumes
docker-compose down -v

# Пересборка образов
docker-compose build --no-cache

# Просмотр логов
docker-compose logs -f [service_name]
```

### Управление базой данных
```bash
# Подключение к PostgreSQL
docker-compose exec postgres psql -U postgres -d valik

# Создание суперпользователя Django
docker-compose exec web python manage.py createsuperuser

# Применение миграций
docker-compose exec web python manage.py migrate

# Создание миграций
docker-compose exec web python manage.py makemigrations
```

### Управление Django
```bash
# Запуск shell
docker-compose exec web python manage.py shell

# Загрузка тестовых данных
docker-compose exec web python manage.py loaddata fixtures.json

# Проверка миграций
docker-compose exec web python manage.py showmigrations
```

## Тестирование

### 1. Тестирование API
```bash
# Тестирование эндпоинтов
curl -X GET http://localhost:8000/api/products/
curl -X GET http://localhost:8000/buyer/
curl -X GET http://localhost:8000/vendor/
curl -X GET http://localhost:8000/sell/

# Тестирование AWS S3
curl -X POST http://localhost:8000/aws/upload -F "file=@test.txt"
```

### 2. Тестирование Telegram ботов
```bash
# Проверка логов ботов на наличие ошибок
docker-compose logs telegram_client | grep ERROR
docker-compose logs telegram_manager | grep ERROR
docker-compose logs telegram_supplier | grep ERROR

# Перезапуск конкретного бота
docker-compose restart telegram_client
```

### 3. Запуск тестов Django
```bash
# Запуск всех тестов
docker-compose exec web python manage.py test

# Запуск тестов конкретного приложения
docker-compose exec web python manage.py test buyer
docker-compose exec web python manage.py test vendor
docker-compose exec web python manage.py test product
```

## Отладка

### Просмотр логов
```bash
# Все логи
docker-compose logs

# Логи конкретного сервиса
docker-compose logs web
docker-compose logs postgres
docker-compose logs redis

# Логи в реальном времени
docker-compose logs -f web
```

### Диагностика проблем
```bash
# Проверка статуса контейнеров
docker-compose ps

# Проверка использования ресурсов
docker stats

# Вход в контейнер для отладки
docker-compose exec web bash
docker-compose exec postgres bash
```

### Общие проблемы и решения

#### Проблема: База данных не доступна
```bash
# Проверить статус postgres
docker-compose ps postgres

# Проверить логи postgres
docker-compose logs postgres

# Перезапустить postgres
docker-compose restart postgres
```

#### Проблема: Миграции не применяются
```bash
# Принудительное применение миграций
docker-compose exec web python manage.py migrate --fake-initial

# Сброс миграций (внимание: удалит данные!)
docker-compose exec web python manage.py migrate zero
docker-compose exec web python manage.py migrate
```

#### Проблема: Telegram боты не запускаются
```bash
# Проверить переменные окружения
docker-compose exec telegram_client env | grep TELEGRAM

# Проверить логи ботов
docker-compose logs telegram_client

# Перезапустить ботов
docker-compose restart telegram_client telegram_manager telegram_supplier
```

## Production конфигурация

### Изменения для production
```bash
# Установить DEBUG=False
DEBUG=False

# Настроить ALLOWED_HOSTS
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Использовать реальные секретные ключи
DJANGO_SECRET_KEY=ваш-реальный-секретный-ключ

# Настроить AWS переменные
AWS_ACCESS_KEY_ID=ваш-aws-ключ
AWS_SECRET_ACCESS_KEY=ваш-aws-секрет
```

### Запуск в production режиме
```bash
# Использование production docker-compose.yml
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## Мониторинг

### Базовый мониторинг
```bash
# Статус всех сервисов
docker-compose ps

# Использование ресурсов
docker stats

# Проверка дискового пространства
docker system df
```

### Логи и ошибки
```bash
# Поиск ошибок в логах
docker-compose logs | grep ERROR

# Логи за последние 100 строк
docker-compose logs --tail=100 web

# Логи с временными метками
docker-compose logs -t web
```

## Резервное копирование

### База данных
```bash
# Экспорт базы данных
docker-compose exec postgres pg_dump -U postgres valik > backup.sql

# Импорт базы данных
docker-compose exec -T postgres psql -U postgres valik < backup.sql
```

### Медиа файлы
```bash
# Копирование медиа файлов
docker cp $(docker-compose ps -q web):/app/media ./media_backup
```

## Очистка

### Удаление неиспользуемых ресурсов
```bash
# Очистка Docker
docker system prune -a

# Удаление volumes
docker-compose down -v

# Удаление образов
docker rmi $(docker images -f "dangling=true" -q)
```
