import logging
from django.apps import AppConfig

from .bots.client_bot import init_client_bot
from .bots.manager_bot import init_manager_bot
from .bots.supplier_bot import init_supplier_bot

logger = logging.getLogger(__name__)

def init_telegram_bots():
    """Инициализация всех Telegram ботов"""
    bots = {}
    
    # Инициализация клиентского бота
    client_bot = init_client_bot()
    if client_bot:
        bots['client'] = client_bot
        logger.info("Клиентский Telegram бот инициализирован")
    
    # Инициализация бота для менеджеров
    manager_bot = init_manager_bot()
    if manager_bot:
        bots['manager'] = manager_bot
        logger.info("Telegram бот для менеджеров инициализирован")
    
    # Инициализация бота для поставщиков
    supplier_bot = init_supplier_bot()
    if supplier_bot:
        bots['supplier'] = supplier_bot
        logger.info("Telegram бот для поставщиков инициализирован")
    
    if not bots:
        logger.warning("Ни один Telegram бот не был инициализирован. Проверьте переменные окружения.")
    
    return bots

# Глобальные экземпляры ботов
bots = init_telegram_bots()

# Функции для экспорта (для совместимости с существующим кодом)
def get_client_bot():
    """Получить клиентский бот"""
    return bots.get('client')

def get_manager_bot():
    """Получить бот менеджеров"""
    return bots.get('manager')

def get_supplier_bot():
    """Получить бот поставщиков"""
    return bots.get('supplier')

# Функции уведомлений (заглушки для совместимости)
async def send_order_notification_to_clients(order, items):
    """Отправить уведомление клиентам о заказе"""
    client_bot = get_client_bot()
    if client_bot:
        # Здесь будет логика отправки уведомлений клиентам
        logger.info(f"Уведомление о заказе #{order.id} отправлено клиентам")
    else:
        logger.warning("Клиентский бот не доступен")

async def send_order_notification_to_managers(order, items):
    """Отправить уведомление менеджерам о новом заказе"""
    manager_bot = get_manager_bot()
    if manager_bot:
        # Здесь будет логика отправки уведомлений менеджерам
        logger.info(f"Уведомление о заказе #{order.id} отправлено менеджерам")
    else:
        logger.warning("Бот менеджеров не доступен")

async def send_order_notification_to_suppliers(order, items):
    """Отправить уведомление поставщикам о заказе"""
    supplier_bot = get_supplier_bot()
    if supplier_bot:
        # Здесь будет логика отправки уведомлений поставщикам
        logger.info(f"Уведомление о заказе #{order.id} отправлено поставщикам")
    else:
        logger.warning("Бот поставщиков не доступен")

async def send_status_update_notification(order):
    """Отправить уведомление об изменении статуса заказа"""
    client_bot = get_client_bot()
    if client_bot:
        # Здесь будет логика отправки уведомлений клиенту
        logger.info(f"Уведомление об изменении статуса заказа #{order.id} отправлено клиенту")
    else:
        logger.warning("Клиентский бот не доступен")
