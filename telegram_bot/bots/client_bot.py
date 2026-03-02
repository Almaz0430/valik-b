import os
import logging
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from asgiref.sync import sync_to_async

from ..models import TelegramSession, TelegramAuthState
from buyer.models import Buyer

logger = logging.getLogger(__name__)

class ClientTelegramBot:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_CLIENT_BOT_TOKEN')
        self.chat_id = os.getenv('TELEGRAM_CLIENT_CHAT_ID')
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
        
        if session and session.role == 'client':
            await update.message.reply_text(
                f"Добро пожаловать, {session.user.name or 'Клиент'}! "
                "Вы автоматически авторизованы как клиент."
            )
            await self.send_client_menu(update, context, 'Меню клиента:')
        elif session and session.role == 'admin':
            await update.message.reply_text(
                "Вы авторизованы как менеджер. "
                "Пожалуйста, используйте бота для менеджеров."
            )
            await self.logout_user(user_id)
        else:
            await self.send_auth_menu(update, context, 'Добро пожаловать в систему отслеживания заказов!')
    
    async def help_command(self, update: Update, context):
        """Обработка команды /help"""
        help_text = '''Доступные команды:

/start - Открыть главное меню
/help - Показать список команд
/menu - Открыть главное меню
/logout - Выйти из аккаунта'''
        
        await update.message.reply_text(help_text)
    
    async def menu_command(self, update: Update, context):
        """Обработка команды /menu"""
        user_id = update.effective_user.id
        session = await self.get_user_session(user_id)
        
        if session and session.role == 'client':
            await self.send_client_menu(update, context, 'Меню клиента:')
        elif session and session.role == 'admin':
            await update.message.reply_text(
                'Вы авторизованы как менеджер. '
                'Пожалуйста, используйте бота для менеджеров.'
            )
            await self.logout_user(user_id)
        else:
            await self.send_auth_menu(update, context, 'Для начала работы необходимо авторизоваться:')
    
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
        
        if auth_state and auth_state.state == 'awaiting_phone':
            await self.handle_phone_auth(update, context, message_text)
    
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
                
                if session.role == 'client':
                    await self.handle_client_actions(update, context, parts)
        except Exception as e:
            logger.error(f"Error in callback handler: {e}")
            await query.edit_message_text(f'Произошла ошибка: {str(e)}')
    
    async def handle_auth_callback(self, update: Update, context, auth_type):
        """Обработка колбэков авторизации"""
        user_id = update.effective_user.id
        
        if auth_type == 'client':
            # Создаем состояние ожидания телефона
            await self.create_auth_state(user_id, 'awaiting_phone')
            await update.callback_query.edit_message_text(
                'Введите номер телефона, который вы указывали при оформлении заказа:'
            )
        elif auth_type == 'admin':
            await update.callback_query.edit_message_text(
                'Для авторизации как менеджер, пожалуйста, используйте бота для менеджеров.'
            )
    
    async def handle_phone_auth(self, update: Update, context, phone):
        """Обработка авторизации по телефону"""
        user_id = update.effective_user.id
        
        # Ищем клиента по телефону
        try:
            buyer = await sync_to_async(Buyer.objects.filter(phone=phone).first)()
            
            if buyer:
                # Обновляем telegram_id
                buyer.telegram_id = str(user_id)
                await sync_to_async(buyer.save)()
                
                # Создаем сессию
                await self.create_user_session(user_id, buyer, 'client')
                
                # Удаляем состояние авторизации
                await self.delete_auth_state(user_id)
                
                await update.message.reply_text(
                    f'Авторизация успешна! Вы вошли как {buyer.name or buyer.phone or "Клиент"}'
                )
                await self.send_client_menu(update, context, 'Добро пожаловать в меню клиента!')
            else:
                await update.message.reply_text('Пользователь с указанным номером телефона не найден.')
                await self.send_auth_menu(update, context, 'Попробуйте снова или обратитесь к менеджеру:')
                
        except Exception as e:
            logger.error(f"Error in phone auth: {e}")
            await update.message.reply_text('Произошла ошибка при авторизации.')
    
    async def handle_client_actions(self, update: Update, context, parts):
        """Обработка действий клиента"""
        action = parts[0]
        query = update.callback_query
        
        if action == 'client':
            if parts[1] == 'orders':
                await self.show_client_orders(update, context)
            elif parts[1] == 'profile':
                await self.show_client_profile(update, context)
            elif parts[1] == 'order':
                await self.show_order_details(update, context, parts[2])
            elif parts[1] in ['back_to_orders', 'back_to_menu']:
                if parts[1] == 'back_to_orders':
                    await self.show_client_orders(update, context)
                else:
                    await self.send_client_menu(update, context, 'Главное меню:')
    
    async def send_auth_menu(self, update: Update, context, message):
        """Отправка меню авторизации"""
        keyboard = [[InlineKeyboardButton('Найти заказ', callback_data='auth:client')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.message:
            await update.message.reply_text(message, reply_markup=reply_markup)
        else:
            await update.callback_query.edit_message_text(message, reply_markup=reply_markup)
    
    async def send_client_menu(self, update: Update, context, message):
        """Отправка клиентского меню"""
        keyboard = [
            [InlineKeyboardButton('Мои заказы', callback_data='client:orders')],
            [InlineKeyboardButton('Мой профиль', callback_data='client:profile')],
            [InlineKeyboardButton('Выйти из аккаунта', callback_data='logout')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.message:
            await update.message.reply_text(message, reply_markup=reply_markup)
        else:
            await update.callback_query.edit_message_text(message, reply_markup=reply_markup)
    
    async def show_client_orders(self, update: Update, context):
        """Показать заказы клиента"""
        user_id = update.effective_user.id
        session = await self.get_user_session(user_id)
        
        if not session or not session.user:
            await update.callback_query.edit_message_text('Необходимо авторизоваться для просмотра заказов.')
            return
        
        # Здесь будет логика получения заказов из sell приложения
        # Временно показываем заглушку
        keyboard = [[InlineKeyboardButton('Вернуться в меню', callback_data='client:back_to_menu')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            'Функция просмотра заказов в разработке...', 
            reply_markup=reply_markup
        )
    
    async def show_client_profile(self, update: Update, context):
        """Показать профиль клиента"""
        user_id = update.effective_user.id
        session = await self.get_user_session(user_id)
        
        if not session or not session.user:
            await update.callback_query.edit_message_text('Информация о профиле недоступна.')
            return
        
        buyer = session.user
        message = f'''🧑‍💼 *Информация о вашем профиле*

Имя: {buyer.name or 'Не указано'}
Телефон: {buyer.phone or 'Не указан'}
Email: {buyer.email or 'Не указано'}'''
        
        keyboard = [[InlineKeyboardButton('Вернуться в меню', callback_data='client:back_to_menu')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            message, 
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def show_order_details(self, update: Update, context, order_id):
        """Показать детали заказа"""
        keyboard = [
            [InlineKeyboardButton('Назад к заказам', callback_data='client:back_to_orders')],
            [InlineKeyboardButton('Вернуться в меню', callback_data='client:back_to_menu')]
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
            session = await sync_to_async(TelegramSession.objects.select_related('buyer').get)(
                telegram_id=telegram_id, is_active=True, role='client'
            )
            return session
        except TelegramSession.DoesNotExist:
            return None
    
    async def get_user_session(self, telegram_id):
        """Получить сессию пользователя"""
        try:
            return await sync_to_async(TelegramSession.objects.select_related('buyer').get)(
                telegram_id=telegram_id, is_active=True
            )
        except TelegramSession.DoesNotExist:
            return None
    
    async def create_user_session(self, telegram_id, user, role):
        """Создать сессию пользователя"""
        if role == 'client':
            session, created = await sync_to_async(TelegramSession.objects.update_or_create)(
                telegram_id=telegram_id,
                defaults={
                    'buyer': user,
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
            logger.error("Client bot token not configured")

# Глобальный экземпляр бота
client_bot_instance = ClientTelegramBot()

def init_client_bot():
    """Инициализация клиентского Telegram бота"""
    if client_bot_instance.application:
        logger.info("Telegram клиентский бот успешно инициализирован")
        return client_bot_instance
    else:
        logger.warning("Telegram клиентский бот не настроен. Проверьте переменные окружения TELEGRAM_CLIENT_BOT_TOKEN")
        return None
