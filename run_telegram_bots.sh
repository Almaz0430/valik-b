#!/bin/bash

# Скрипт для запуска Telegram ботов

echo "🤖 Запуск Telegram ботов..."

# Проверка наличия .env файла
if [ ! -f .env ]; then
    echo "❌ .env файл не найден. Сначала запустите run_local.sh"
    exit 1
fi

# Активация виртуального окружения
if [ -d "venv" ]; then
    echo "🔧 Активация виртуального окружения..."
    source venv/bin/activate
else
    echo "❌ Виртуальное окружение не найдено. Сначала запустите run_local.sh"
    exit 1
fi

# Проверка токенов
echo "🔑 Проверка токенов Telegram ботов..."
python -c "
import os
from dotenv import load_dotenv

load_dotenv()

bots = {
    'Клиентский': os.getenv('TELEGRAM_CLIENT_BOT_TOKEN'),
    'Менеджеров': os.getenv('TELEGRAM_MANAGER_BOT_TOKEN'),
    'Поставщиков': os.getenv('TELEGRAM_SUPPLIER_BOT_TOKEN')
}

available_bots = []
for name, token in bots.items():
    if token and token != 'токен_бота_для_клиентов' and token != 'токен_бота_для_менеджеров' and token != 'токен_бота_для_поставщиков':
        available_bots.append(name)
        print(f'✅ {name} бот: токен настроен')
    else:
        print(f'❌ {name} бот: токен не настроен')

if not available_bots:
    print('⚠️  Ни один бот не настроен. Добавьте токены в .env файл')
    exit(1)
"

# Функция запуска бота
run_bot() {
    local bot_name=$1
    local bot_module=$2
    echo "🚀 Запуск ${bot_name} бота..."
    
    python -c "
import os
import sys
import django
from dotenv import load_dotenv

load_dotenv()
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'zipzag_back.settings')
django.setup()

try:
    from telegram_bot.bots.${bot_module} import ${bot_module}_bot_instance
    print('✅ ${bot_name} бот успешно запущен')
    ${bot_module}_bot_instance.run()
except Exception as e:
    print(f'❌ Ошибка запуска ${bot_name} бота: {e}')
    sys.exit(1)
" &
    
    local pid=$!
    echo "📋 ${bot_name} бот запущен с PID: $pid"
    echo $pid > "telegram_${bot_module}.pid"
}

# Запуск доступных ботов в фоновом режиме
if [ -n "$TELEGRAM_CLIENT_BOT_TOKEN" ] && [ "$TELEGRAM_CLIENT_BOT_TOKEN" != "токен_бота_для_клиентов" ]; then
    run_bot "Клиентского" "client_bot"
fi

if [ -n "$TELEGRAM_MANAGER_BOT_TOKEN" ] && [ "$TELEGRAM_MANAGER_BOT_TOKEN" != "токен_бота_для_менеджеров" ]; then
    run_bot "Менеджеров" "manager_bot"
fi

if [ -n "$TELEGRAM_SUPPLIER_BOT_TOKEN" ] && [ "$TELEGRAM_SUPPLIER_BOT_TOKEN" != "токен_бота_для_поставщиков" ]; then
    run_bot "Поставщиков" "supplier_bot"
fi

echo ""
echo "🤖 Все боты запущены в фоновом режиме"
echo "📋 Статус:"
if [ -f "telegram_client_bot.pid" ]; then
    echo "   - Клиентский бот: PID $(cat telegram_client_bot.pid)"
fi
if [ -f "telegram_manager_bot.pid" ]; then
    echo "   - Бот менеджеров: PID $(cat telegram_manager_bot.pid)"
fi
if [ -f "telegram_supplier_bot.pid" ]; then
    echo "   - Бот поставщиков: PID $(cat telegram_supplier_bot.pid)"
fi
echo ""
echo "📝 Логи ботов:"
echo "   - Клиентский: tail -f telegram_client_bot.log"
echo "   - Менеджеров: tail -f telegram_manager_bot.log"
echo "   - Поставщиков: tail -f telegram_supplier_bot.log"
echo ""
echo "⏹️  Для остановки всех ботов: ./stop_telegram_bots.sh"
echo ""

# Ожидание прерывания
trap 'echo "🛑 Остановка ботов..."; ./stop_telegram_bots.sh; exit' INT

# Бесконечный цикл для поддержания скрипта активным
while true; do
    sleep 1
done
