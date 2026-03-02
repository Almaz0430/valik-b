#!/bin/bash

# Скрипт для остановки Telegram ботов

echo "🛑 Остановка Telegram ботов..."

# Остановка ботов по PID файлам
bots=("client_bot" "manager_bot" "supplier_bot")

for bot in "${bots[@]}"; do
    if [ -f "telegram_${bot}.pid" ]; then
        pid=$(cat "telegram_${bot}.pid")
        if ps -p $pid > /dev/null 2>&1; then
            echo "🛑 Остановка бота ${bot} (PID: $pid)..."
            kill $pid
            sleep 2
            if ps -p $pid > /dev/null 2>&1; then
                echo "⚠️  Принудительная остановка бота ${bot}..."
                kill -9 $pid
            fi
            echo "✅ Бот ${bot} остановлен"
        else
            echo "⚠️  Процесс бота ${bot} не найден"
        fi
        rm -f "telegram_${bot}.pid"
    fi
done

# Очистка логов (опционально)
read -p "🗑️  Удалить лог файлы ботов? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    rm -f telegram_*_bot.log
    echo "✅ Лог файлы удалены"
fi

echo "🏁 Все боты остановлены"
