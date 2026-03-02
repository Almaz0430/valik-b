import os
import logging
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from asgiref.sync import sync_to_async

from ..models import TelegramSession, TelegramAuthState
from vendor.models import Vendor

logger = logging.getLogger(__name__)

class SupplierTelegramBot:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_SUPPLIER_BOT_TOKEN')
        self.application = None
        
        if self.token:
            self.application = Application.builder().token(self.token).build()
            self.setup_handlers()
    
    def setup_handlers(self):
        """Настройка обработчиков команд и сообщений"""
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("menu", self.menu_command))
        self.application.add_handler(CommandHandler("logout", self.logout_command))
        self.application.add_handler(CallbackQueryHandler(self.callback_handler))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.message_handler))
    
    async def start_command(self, update: Update, context):
        """Обработка команды /start"""
        user_id = update.effective_user.id
        
        # Пробуем автоматическую авторизацию
        session = await self.auto_auth_by_telegram_id(user_id)
        
        if session and session.role == 'vendor':
            await update.message.reply_text(
                f"Добро пожаловать, {session.user.name or 'Поставщик'}! "
                "Вы автоматически авторизованы как поставщик."
            )
            await self.send_supplier_menu(update, context, 'Панель поставщика:')
        elif session and session.role in ['client', 'admin']:
            await update.message.reply_text(
                'Этот бот только для поставщиков. Используйте соответствующего бота.'
            )
            await self.logout_user(user_id)
        else:
            await self.send_auth_menu(update, context, 'Для начала необходимо авторизоваться:')
    
    async def help_command(self, update: Update, context):
        """Обработка команды /help"""
        help_text = '''Команды поставщика:

/start - Главное меню
/help - Список команд
/menu - Главное меню
/logout - Выход'''
        
        await update.message.reply_text(help_text)
    
    async def menu_command(self, update: Update, context):
        """Обработка команды /menu"""
        user_id = update.effective_user.id
        session = await self.get_user_session(user_id)
        
        if session and session.role == 'vendor':
            await self.send_supplier_menu(update, context, 'Панель поставщика:')
        else:
            await self.send_auth_menu(update, context, 'Для начала необходимо авторизоваться:')
    
    async def logout_command(self, update: Update, context):
        """Обработка команды /logout"""
        user_id = update.effective_user.id
        await self.logout_user(user_id)
        await update.message.reply_text('Вы вышли из аккаунта.')
        await self.send_auth_menu(update, context, 'Авторизуйтесь для продолжения:')
    
    async def message_handler(self, update: Update, context):
        """Обработка текстовых сообщений"""
        user_id = update.effective_user.id
        message_text = update.message.text
        
        # Проверяем состояние авторизации
        auth_state = await self.get_auth_state(user_id)
        
        if auth_state and auth_state.state == 'awaiting_supplier_login':
            # Сохраняем логин и запрашиваем пароль
            auth_state.data['login'] = message_text
            auth_state.state = 'awaiting_supplier_password'
            await sync_to_async(auth_state.save)()
            
            await update.message.reply_text('Введите пароль поставщика:')
        elif auth_state and auth_state.state == 'awaiting_supplier_password':
            await self.handle_supplier_auth(update, context, message_text)
    
    async def callback_handler(self, update: Update, context):
        """Обработка нажатий на кнопки"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        user_id = update.effective_user.id
        
        # Разбираем данные: action:id:value
        parts = data.split(':')
        action = parts[0]
        
        try:
            if action == 'auth':
                await self.handle_auth_callback(update, context, parts[1])
            elif action == 'logout':
                await self.logout_user(user_id)
                await query.edit_message_text('Вы успешно вышли из аккаунта.')
                await self.send_auth_menu(update, context, 'Для продолжения работы необходимо авторизоваться:')
            else:
                # Проверяем авторизацию для остальных действий
                session = await self.get_user_session(user_id)
                if not session or session.role != 'vendor':
                    await query.edit_message_text('Необходимо авторизоваться как поставщик.')
                    await self.send_auth_menu(update, context, 'Авторизация:')
                    return
                
                await self.handle_supplier_actions(update, context, parts)
        except Exception as e:
            logger.error(f"Error in callback handler: {e}")
            await query.edit_message_text(f'Произошла ошибка: {str(e)}')
    
    async def handle_auth_callback(self, update: Update, context, auth_type):
        """Обработка колбэков авторизации"""
        user_id = update.effective_user.id
        
        if auth_type == 'supplier':
            # Создаем состояние ожидания логина
            await self.create_auth_state(user_id, 'awaiting_supplier_login')
            await update.callback_query.edit_message_text('Введите логин поставщика:')
        else:
            await update.callback_query.edit_message_text(
                'Этот бот только для поставщиков.'
            )
    
    async def handle_supplier_auth(self, update: Update, context, password):
        """Обработка авторизации поставщика"""
        user_id = update.effective_user.id
        
        try:
            auth_state = await self.get_auth_state(user_id)
            login = auth_state.data.get('login')
            
            # Ищем поставщика по логину/паролю (временно упрощенная логика)
            vendor = await sync_to_async(Vendor.objects.filter(name=login).first)()
            
            if vendor:
                # Обновляем telegram_id
                vendor.telegram_id = str(user_id)
                await sync_to_async(vendor.save)()
                
                # Создаем сессию
                await self.create_user_session(user_id, vendor, 'vendor')
                
                # Удаляем состояние авторизации
                await self.delete_auth_state(user_id)
                
                await update.message.reply_text('Авторизация поставщика успешна!')
                await self.send_supplier_menu(update, context, 'Панель поставщика:')
            else:
                await update.message.reply_text('Неверный логин или пароль.')
                await self.send_auth_menu(update, context, 'Попробуйте снова:')
                
        except Exception as e:
            logger.error(f"Error in supplier auth: {e}")
            await update.message.reply_text('Произошла ошибка при авторизации.')
    
    async def handle_supplier_actions(self, update: Update, context, parts):
        """Обработка действий поставщика"""
        action = parts[0]
        query = update.callback_query
        
        if action == 'supplier':
            if parts[1] == 'items':
                await self.show_supplier_items(update, context)
            elif parts[1] == 'filter':
                await self.send_supplier_filter_menu(update, context)
            elif parts[1] == 'back_to_menu':
                await self.send_supplier_menu(update, context, 'Панель поставщика:')
            elif parts[1] == 'item':
                await self.show_supplier_item(update, context, parts[2])
        elif action == 'itemstatus':
            await self.change_item_status(update, context, int(parts[1]), int(parts[2]))
    
    async def send_auth_menu(self, update: Update, context, message):
        """Отправка меню авторизации"""
        keyboard = [[InlineKeyboardButton('Войти как поставщик', callback_data='auth:supplier')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.message:
            await update.message.reply_text(message, reply_markup=reply_markup)
        else:
            await update.callback_query.edit_message_text(message, reply_markup=reply_markup)
    
    async def send_supplier_menu(self, update: Update, context, message):
        """Отправка меню поставщика"""
        keyboard = [
            [InlineKeyboardButton('Мои позиции', callback_data='supplier:items')],
            [InlineKeyboardButton('Фильтр по статусу', callback_data='supplier:filter')],
            [InlineKeyboardButton('Выйти', callback_data='logout')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.message:
            await update.message.reply_text(message, reply_markup=reply_markup)
        else:
            await update.callback_query.edit_message_text(message, reply_markup=reply_markup)
    
    async def send_supplier_filter_menu(self, update: Update, context):
        """Отправка меню фильтрации поставщика"""
        keyboard = [
            [
                InlineKeyboardButton('Ожидает', callback_data='supplier:items:0'),
                InlineKeyboardButton('В сборке', callback_data='supplier:items:1')
            ],
            [
                InlineKeyboardButton('Готов к отправке', callback_data='supplier:items:2'),
                InlineKeyboardButton('В пути', callback_data='supplier:items:3')
            ],
            [
                InlineKeyboardButton('Доставлен', callback_data='supplier:items:4'),
                InlineKeyboardButton('Отменен', callback_data='supplier:items:5')
            ],
            [InlineKeyboardButton('Назад', callback_data='supplier:back_to_menu')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            'Выберите статус:',
            reply_markup=reply_markup
        )
    
    async def show_supplier_items(self, update: Update, context):
        """Показать позиции поставщика"""
        # Временно показываем заглушку
        keyboard = [[InlineKeyboardButton('В меню', callback_data='supplier:back_to_menu')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            'Функция просмотра позиций в разработке...', 
            reply_markup=reply_markup
        )
    
    async def show_supplier_item(self, update: Update, context, item_id):
        """Показать детали позиции"""
        keyboard = [
            [
                InlineKeyboardButton('🔧 В сборке', callback_data=f'itemstatus:{item_id}:1'),
                InlineKeyboardButton('📦 Готов к отправке', callback_data=f'itemstatus:{item_id}:2')
            ],
            [
                InlineKeyboardButton('🚚 В пути', callback_data=f'itemstatus:{item_id}:3'),
                InlineKeyboardButton('✅ Доставлен', callback_data=f'itemstatus:{item_id}:4')
            ],
            [InlineKeyboardButton('❌ Отменить', callback_data=f'itemstatus:{item_id}:5')],
            [InlineKeyboardButton('⬅️ Назад', callback_data='supplier:items')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            f'Детали позиции #{item_id} в разработке...', 
            reply_markup=reply_markup
        )
    
    async def change_item_status(self, update: Update, context, item_id, status):
        """Изменение статуса позиции"""
        keyboard = [
            [InlineKeyboardButton('⬅️ Назад', callback_data='supplier:items')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        status_names = {0: 'Ожидает', 1: 'В сборке', 2: 'Готов к отправке', 3: 'В пути', 4: 'Доставлен', 5: 'Отменен'}
        
        await update.callback_query.edit_message_text(
            f'Статус позиции #{item_id} обновлен на "{status_names.get(status, "Неизвестно")}"', 
            reply_markup=reply_markup
        )
    
    # Вспомогательные методы для работы с сессиями
    async def auto_auth_by_telegram_id(self, telegram_id):
        """Автоматическая авторизация по telegram_id"""
        try:
            session = await sync_to_async(TelegramSession.objects.select_related('vendor').get)(
                telegram_id=telegram_id, is_active=True, role='vendor'
            )
            return session
        except TelegramSession.DoesNotExist:
            return None
    
    async def get_user_session(self, telegram_id):
        """Получить сессию пользователя"""
        try:
            return await sync_to_async(TelegramSession.objects.select_related('vendor').get)(
                telegram_id=telegram_id, is_active=True
            )
        except TelegramSession.DoesNotExist:
            return None
    
    async def create_user_session(self, telegram_id, user, role):
        """Создать сессию пользователя"""
        if role == 'vendor':
            session, created = await sync_to_async(TelegramSession.objects.update_or_create)(
                telegram_id=telegram_id,
                defaults={
                    'vendor': user,
                    'role': role,
                    'is_active': True
                }
            )
        return session
    
    async def logout_user(self, telegram_id):
        """Выйти из аккаунта"""
        await sync_to_async(TelegramSession.objects.filter(telegram_id=telegram_id).update)(
            is_active=False
        )
        await self.delete_auth_state(telegram_id)
    
    async def get_auth_state(self, telegram_id):
        """Получить состояние авторизации"""
        try:
            return await sync_to_async(TelegramAuthState.objects.get)(
                telegram_id=telegram_id,
                expires_at__gt=datetime.now()
            )
        except TelegramAuthState.DoesNotExist:
            return None
    
    async def create_auth_state(self, telegram_id, state, data=None):
        """Создать состояние авторизации"""
        await sync_to_async(TelegramAuthState.objects.update_or_create)(
            telegram_id=telegram_id,
            defaults={
                'state': state,
                'data': data or {},
                'expires_at': datetime.now() + timedelta(hours=1)
            }
        )
    
    async def delete_auth_state(self, telegram_id):
        """Удалить состояние авторизации"""
        await sync_to_async(TelegramAuthState.objects.filter(telegram_id=telegram_id).delete)()
    
    def run(self):
        """Запуск бота"""
        if self.application:
            self.application.run_polling(allowed_updates=Update.ALL_TYPES)
        else:
            logger.error("Supplier bot token not configured")

# Глобальный экземпляр бота
supplier_bot_instance = SupplierTelegramBot()

def init_supplier_bot():
    """Инициализация Telegram бота для поставщиков"""
    if supplier_bot_instance.application:
        logger.info("Telegram бот для поставщиков успешно инициализирован")
        return supplier_bot_instance
    else:
        logger.warning("Telegram бот для поставщиков не настроен. Проверьте переменные окружения TELEGRAM_SUPPLIER_BOT_TOKEN")
        return None
