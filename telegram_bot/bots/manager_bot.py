import os
import logging
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from asgiref.sync import sync_to_async

from ..models import TelegramSession, TelegramAuthState
from django.contrib.auth import get_user_model

User = get_user_model()

logger = logging.getLogger(__name__)

# Статусы заказов
ORDER_STATUSES = {
    0: 'Заказ создан',
    1: 'В сборке',
    2: 'Готов к отправке',
    3: 'В пути',
    4: 'Доставлен',
    5: 'Отменен'
}

class ManagerTelegramBot:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_MANAGER_BOT_TOKEN')
        self.chat_id = os.getenv('TELEGRAM_MANAGER_CHAT_ID')
        self.application = None
        
        if self.token:
            self.application = Application.builder().token(self.token).build()
            self.setup_handlers()
    
    def setup_handlers(self):
        """Настройка обработчиков команд и сообщений"""
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("menu", self.menu_command))
        self.application.add_handler(CommandHandler("orders", self.orders_command))
        self.application.add_handler(CommandHandler("logout", self.logout_command))
        self.application.add_handler(CallbackQueryHandler(self.callback_handler))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.message_handler))
    
    async def start_command(self, update: Update, context):
        """Обработка команды /start"""
        user_id = update.effective_user.id
        
        # Пробуем автоматическую авторизацию
        session = await self.auto_auth_by_telegram_id(user_id)
        
        if session and session.role == 'admin':
            await update.message.reply_text(
                f"Добро пожаловать, {session.user.username or session.user.first_name or 'Менеджер'}! "
                "Вы автоматически авторизованы как менеджер."
            )
            await self.send_admin_menu(update, context, 'Панель менеджера:')
        elif session and session.role == 'client':
            await update.message.reply_text(
                'Вы авторизованы как клиент. '
                'Пожалуйста, используйте бота для клиентов.'
            )
            await self.logout_user(user_id)
        else:
            await self.send_auth_menu(update, context, 'Добро пожаловать в систему управления заказами!')
    
    async def help_command(self, update: Update, context):
        """Обработка команды /help"""
        help_text = '''Доступные команды для менеджера:

/start - Открыть главное меню
/help - Показать список команд
/menu - Открыть главное меню
/orders - Показать все заказы
/status {id} - Показать статус заказа по ID
/logout - Выйти из аккаунта'''
        
        await update.message.reply_text(help_text)
    
    async def menu_command(self, update: Update, context):
        """Обработка команды /menu"""
        user_id = update.effective_user.id
        session = await self.get_user_session(user_id)
        
        if session and session.role == 'admin':
            await self.send_admin_menu(update, context, 'Панель менеджера:')
        elif session and session.role == 'client':
            await update.message.reply_text(
                'Вы авторизованы как клиент. '
                'Пожалуйста, используйте бота для клиентов.'
            )
            await self.logout_user(user_id)
        else:
            await self.send_auth_menu(update, context, 'Для начала работы необходимо авторизоваться:')
    
    async def orders_command(self, update: Update, context):
        """Обработка команды /orders"""
        user_id = update.effective_user.id
        session = await self.get_user_session(user_id)
        
        if session and session.role == 'admin':
            await self.show_all_orders(update, context)
        else:
            await update.message.reply_text('Для просмотра заказов необходимо авторизоваться как менеджер.')
    
    async def logout_command(self, update: Update, context):
        """Обработка команды /logout"""
        user_id = update.effective_user.id
        await self.logout_user(user_id)
        await update.message.reply_text('Вы успешно вышли из аккаунта.')
        await self.send_auth_menu(update, context, 'Для продолжения работы необходимо авторизоваться:')
    
    async def message_handler(self, update: Update, context):
        """Обработка текстовых сообщений"""
        user_id = update.effective_user.id
        message_text = update.message.text
        
        # Проверяем состояние авторизации
        auth_state = await self.get_auth_state(user_id)
        
        if auth_state and auth_state.state == 'awaiting_admin_login':
            # Сохраняем логин и запрашиваем пароль
            auth_state.data['login'] = message_text
            auth_state.state = 'awaiting_admin_password'
            await sync_to_async(auth_state.save)()
            
            await update.message.reply_text('Введите пароль менеджера:')
        elif auth_state and auth_state.state == 'awaiting_admin_password':
            await self.handle_admin_auth(update, context, message_text)
    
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
                if not session:
                    await query.edit_message_text('Для использования этой функции необходимо авторизоваться.')
                    await self.send_auth_menu(update, context, 'Выберите способ авторизации:')
                    return
                
                if session.role == 'admin':
                    await self.handle_admin_actions(update, context, parts)
        except Exception as e:
            logger.error(f"Error in callback handler: {e}")
            await query.edit_message_text(f'Произошла ошибка: {str(e)}')
    
    async def handle_auth_callback(self, update: Update, context, auth_type):
        """Обработка колбэков авторизации"""
        user_id = update.effective_user.id
        
        if auth_type == 'admin':
            # Создаем состояние ожидания логина
            await self.create_auth_state(user_id, 'awaiting_admin_login')
            await update.callback_query.edit_message_text('Введите логин менеджера:')
        elif auth_type == 'client':
            await update.callback_query.edit_message_text(
                'Этот бот предназначен только для менеджеров. '
                'Для авторизации как клиент используйте бота для клиентов.'
            )
    
    async def handle_admin_auth(self, update: Update, context, password):
        """Обработка авторизации менеджера"""
        user_id = update.effective_user.id
        
        try:
            auth_state = await self.get_auth_state(user_id)
            login = auth_state.data.get('login')
            
            # Ищем пользователя по логину и паролю
            user = await sync_to_async(User.objects.filter(username=login).first)()
            
            if user and user.check_password(password):
                # Обновляем telegram_id
                user.telegram_id = str(user_id)
                await sync_to_async(user.save)()
                
                # Создаем сессию
                await self.create_user_session(user_id, user, 'admin')
                
                # Удаляем состояние авторизации
                await self.delete_auth_state(user_id)
                
                await update.message.reply_text('Авторизация менеджера успешна!')
                await self.send_admin_menu(update, context, 'Добро пожаловать в панель менеджера!')
            else:
                await update.message.reply_text('Ошибка авторизации. Неверный логин или пароль менеджера.')
                await self.send_auth_menu(update, context, 'Попробуйте снова:')
                
        except Exception as e:
            logger.error(f"Error in admin auth: {e}")
            await update.message.reply_text('Произошла ошибка при авторизации.')
    
    async def handle_admin_actions(self, update: Update, context, parts):
        """Обработка действий менеджера"""
        action = parts[0]
        query = update.callback_query
        
        if action == 'admin':
            if parts[1] == 'orders':
                await self.show_all_orders(update, context)
            elif parts[1] == 'filter':
                await self.send_filter_menu(update, context)
            elif parts[1] == 'stats':
                await query.edit_message_text('Функция статистики заказов будет доступна в ближайшее время.')
            elif parts[1] == 'back_to_menu':
                await self.send_admin_menu(update, context, 'Главное меню менеджера:')
        elif action == 'filter':
            await self.filter_orders_by_status(update, context, int(parts[1]))
        elif action == 'status':
            await self.change_order_status(update, context, int(parts[1]), int(parts[2]))
        elif action == 'view':
            await self.show_order_details(update, context, int(parts[1]))
    
    async def send_auth_menu(self, update: Update, context, message):
        """Отправка меню авторизации"""
        keyboard = [[InlineKeyboardButton('Зайти', callback_data='auth:admin')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.message:
            await update.message.reply_text(message, reply_markup=reply_markup)
        else:
            await update.callback_query.edit_message_text(message, reply_markup=reply_markup)
    
    async def send_admin_menu(self, update: Update, context, message):
        """Отправка меню менеджера"""
        keyboard = [
            [InlineKeyboardButton('📋 Все заказы', callback_data='admin:orders')],
            [InlineKeyboardButton('🔍 Фильтр по статусу', callback_data='admin:filter')],
            [InlineKeyboardButton('📊 Статистика', callback_data='admin:stats')],
            [InlineKeyboardButton('🚪 Выйти из аккаунта', callback_data='logout')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.message:
            await update.message.reply_text(message, reply_markup=reply_markup)
        else:
            await update.callback_query.edit_message_text(message, reply_markup=reply_markup)
    
    async def send_filter_menu(self, update: Update, context):
        """Отправка меню фильтрации"""
        keyboard = [
            [
                InlineKeyboardButton(ORDER_STATUSES[0], callback_data='filter:0'),
                InlineKeyboardButton(ORDER_STATUSES[1], callback_data='filter:1')
            ],
            [
                InlineKeyboardButton(ORDER_STATUSES[2], callback_data='filter:2'),
                InlineKeyboardButton(ORDER_STATUSES[4], callback_data='filter:4')
            ],
            [
                InlineKeyboardButton(ORDER_STATUSES[5], callback_data='filter:5')
            ],
            [
                InlineKeyboardButton('Вернуться в меню', callback_data='admin:back_to_menu')
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            'Выберите статус для фильтрации заказов:',
            reply_markup=reply_markup
        )
    
    async def show_all_orders(self, update: Update, context):
        """Показать все заказы"""
        # Временно показываем заглушку
        keyboard = [[InlineKeyboardButton('Вернуться в меню', callback_data='admin:back_to_menu')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            'Функция просмотра заказов в разработке...', 
            reply_markup=reply_markup
        )
    
    async def filter_orders_by_status(self, update: Update, context, status):
        """Фильтрация заказов по статусу"""
        keyboard = [
            [InlineKeyboardButton('К фильтрам', callback_data='admin:filter')],
            [InlineKeyboardButton('В главное меню', callback_data='admin:back_to_menu')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            f'Заказы со статусом "{ORDER_STATUSES[status]}" в разработке...', 
            reply_markup=reply_markup
        )
    
    async def change_order_status(self, update: Update, context, order_id, new_status):
        """Изменение статуса заказа"""
        keyboard = [
            [InlineKeyboardButton('К списку заказов', callback_data='admin:orders')],
            [InlineKeyboardButton('В главное меню', callback_data='admin:back_to_menu')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            f'Статус заказа #{order_id} изменен на "{ORDER_STATUSES[new_status]}"', 
            reply_markup=reply_markup
        )
    
    async def show_order_details(self, update: Update, context, order_id):
        """Показать детали заказа"""
        keyboard = [
            [InlineKeyboardButton('К списку заказов', callback_data='admin:orders')],
            [InlineKeyboardButton('В главное меню', callback_data='admin:back_to_menu')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            f'Детали заказа #{order_id} в разработке...', 
            reply_markup=reply_markup
        )
    
    # Вспомогательные методы для работы с сессиями
    async def auto_auth_by_telegram_id(self, telegram_id):
        """Автоматическая авторизация по telegram_id"""
        try:
            session = await sync_to_async(TelegramSession.objects.select_related('admin_user').get)(
                telegram_id=telegram_id, is_active=True, role='admin'
            )
            return session
        except TelegramSession.DoesNotExist:
            return None
    
    async def get_user_session(self, telegram_id):
        """Получить сессию пользователя"""
        try:
            return await sync_to_async(TelegramSession.objects.select_related('admin_user').get)(
                telegram_id=telegram_id, is_active=True
            )
        except TelegramSession.DoesNotExist:
            return None
    
    async def create_user_session(self, telegram_id, user, role):
        """Создать сессию пользователя"""
        if role == 'admin':
            session, created = await sync_to_async(TelegramSession.objects.update_or_create)(
                telegram_id=telegram_id,
                defaults={
                    'admin_user': user,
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
            logger.error("Manager bot token not configured")

# Глобальный экземпляр бота
manager_bot_instance = ManagerTelegramBot()

def init_manager_bot():
    """Инициализация Telegram бота для менеджеров"""
    if manager_bot_instance.application:
        logger.info("Telegram бот для менеджеров успешно инициализирован")
        return manager_bot_instance
    else:
        logger.warning("Telegram бот для менеджеров не настроен. Проверьте переменные окружения TELEGRAM_MANAGER_BOT_TOKEN")
        return None
