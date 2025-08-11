import telebot
from config import TELEGRAM_TOKEN
from telebot.util import quick_markup
import json
from datetime import datetime
import time
import logging

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def init_json_db():
    try:
        with open('bot_data.json', 'r', encoding='utf-8') as file:
            data = json.load(file)
    except FileNotFoundError:
        data = {'users': [], 'notes': []}
        with open('bot_data.json', 'w', encoding='utf-8') as file:
            json.dump(data, file, ensure_ascii=False, indent=4)
    return data

db = init_json_db()

# Создаем бота с настройками для лучшей стабильности
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# Словарь для хранения последних сообщений пользователей
user_messages = {}

# Функция для безопасной отправки сообщений
def safe_send_message(chat_id, text, **kwargs):
    """Безопасная отправка сообщений с обработкой ошибок"""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            result = bot.send_message(chat_id, text, **kwargs)
            # Сохраняем ID сообщения для последующего редактирования
            user_messages[chat_id] = result.message_id
            return result
        except Exception as e:
            logger.error(f"Ошибка отправки сообщения (попытка {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # Экспоненциальная задержка
            else:
                logger.error(f"Не удалось отправить сообщение после {max_retries} попыток")
                raise

# Функция для безопасного редактирования сообщений
def safe_edit_message(chat_id, text, **kwargs):
    """Безопасное редактирование сообщений с обработкой ошибок"""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            if chat_id in user_messages:
                return bot.edit_message_text(
                    text, 
                    chat_id=chat_id, 
                    message_id=user_messages[chat_id], 
                    **kwargs
                )
            else:
                # Если нет сохраненного сообщения, отправляем новое
                return safe_send_message(chat_id, text, **kwargs)
        except Exception as e:
            logger.error(f"Ошибка редактирования сообщения (попытка {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
            else:
                # Если редактирование не удалось, отправляем новое сообщение
                logger.error(f"Не удалось отредактировать сообщение, отправляем новое")
                return safe_send_message(chat_id, text, **kwargs)

# Функция для безопасного удаления сообщений
def safe_delete_message(chat_id, message_id):
    """Безопасное удаление сообщений с обработкой ошибок"""
    try:
        bot.delete_message(chat_id, message_id)
    except Exception as e:
        logger.error(f"Ошибка удаления сообщения: {e}")

@bot.message_handler(commands=['start'])
def send_welcome(message):
    try:
        keyboard = quick_markup({
            '📝 Создать заметку': {'callback_data': 'create_note'},
            '📋 Мои заметки': {'callback_data': 'my_notes'},
            '🔍 Поиск заметок': {'callback_data': 'search_notes'},
            '❓ Помощь': {'callback_data': 'help'}
        })
        
        # Подсчитываем статистику
        total_notes = len(db['notes'])
        completed_notes = sum(1 for note in db['notes'] if note.get('completed', False))
        pending_notes = total_notes - completed_notes
        
        welcome_text = f"""
🎉 *Добро пожаловать в NotesBot!*

Я помогу тебе организовать твои мысли и идеи. Вот что я умею:

• 📝 Создавать красивые заметки
• 📋 Просматривать все твои заметки  
• 🔍 Искать нужные заметки
• ✅ Отмечать выполненные задачи
• 🗑️ Удалять ненужные заметки
• 💾 Безопасно сохранять данные

📊 *Ваша статистика:*
• Всего заметок: {total_notes}
• ✅ Выполнено: {completed_notes}
• ⏳ В процессе: {pending_notes}

Выбери действие ниже 👇
"""
        safe_send_message(message.chat.id, welcome_text, parse_mode='Markdown', reply_markup=keyboard)
    except Exception as e:
        logger.error(f"Ошибка в send_welcome: {e}")
        safe_send_message(message.chat.id, "Произошла ошибка. Попробуйте еще раз.")

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    try:
        if call.data == 'create_note':
            create_note(call.message)
        elif call.data == 'my_notes':
            show_notes(call.message, page=0)
        elif call.data.startswith('page_'):
            page = int(call.data.split('_')[1])
            show_notes(call.message, page=page)
        elif call.data.startswith('delete_'):
            note_index = int(call.data.split('_')[1])
            delete_note(call.message, note_index)
        elif call.data.startswith('toggle_'):
            note_index = int(call.data.split('_')[1])
            toggle_note_status(call.message, note_index)
        elif call.data.startswith('view_'):
            note_index = int(call.data.split('_')[1])
            view_note_details(call.message, note_index)
        elif call.data == 'search_notes':
            # Редактируем текущее сообщение для поиска
            search_text = "🔍 Введите запрос для поиска заметок:"
            result = safe_edit_message(call.message.chat.id, search_text)
            # Сохраняем ID промежуточного сообщения для последующего удаления
            user_messages[f"{call.message.chat.id}_search_temp"] = result.message_id
            bot.register_next_step_handler(call.message, search_notes)
        elif call.data == 'help':
            help_text = """
🤖 *Справка по использованию NotesBot*

*Основные команды:*
• `/start` - Главное меню
• `📋 Мои заметки` - Показать все заметки
• `📝 Создать заметку` - Создать новую заметку

*Как создать заметку:*
1. Нажми "📝 Создать заметку"
2. Введи название заметки
3. Добавь описание
4. Готово! Заметка сохранена

*Управление заметками:*
• ✅ Отметить как выполненную
• ❌ Отметить как невыполненную
• 🗑️ Удалить заметку
• 👁️ Просмотреть полное описание

*Функции:*
• 📝 Создание заметок с названием и описанием
• 📋 Просмотр всех заметок с пагинацией
• 🔍 Поиск по заметкам
• ✅ Отслеживание статуса выполнения
• 💾 Автоматическое сохранение

*Советы:*
• Используй эмодзи в названиях для лучшей организации
• Делай описания подробными
• Регулярно просматривай свои заметки
• Отмечай выполненные задачи
"""
            keyboard = quick_markup({
                '🔙 Назад': {'callback_data': 'back_to_menu'}
            })
            safe_edit_message(call.message.chat.id, help_text, parse_mode='Markdown', reply_markup=keyboard)
        elif call.data == 'back_to_menu':
            # Редактируем текущее сообщение, возвращаясь в главное меню
            try:
                keyboard = quick_markup({
                    '📝 Создать заметку': {'callback_data': 'create_note'},
                    '📋 Мои заметки': {'callback_data': 'my_notes'},
                    '🔍 Поиск заметок': {'callback_data': 'search_notes'},
                    '❓ Помощь': {'callback_data': 'help'}
                })
                
                # Подсчитываем статистику
                total_notes = len(db['notes'])
                completed_notes = sum(1 for note in db['notes'] if note.get('completed', False))
                pending_notes = total_notes - completed_notes
                
                welcome_text = f"""
🎉 *Добро пожаловать в NotesBot!*

Я помогу тебе организовать твои мысли и идеи. Вот что я умею:

• 📝 Создавать красивые заметки
• 📋 Просматривать все твои заметки  
• 🔍 Искать нужные заметки
• ✅ Отмечать выполненные задачи
• 🗑️ Удалять ненужные заметки
• 💾 Безопасно сохранять данные

📊 *Ваша статистика:*
• Всего заметок: {total_notes}
• ✅ Выполнено: {completed_notes}
• ⏳ В процессе: {pending_notes}

Выбери действие ниже 👇
"""
                safe_edit_message(call.message.chat.id, welcome_text, parse_mode='Markdown', reply_markup=keyboard)
            except Exception as e:
                logger.error(f"Ошибка в back_to_menu: {e}")
                safe_edit_message(call.message.chat.id, "Произошла ошибка. Попробуйте еще раз.")
    except Exception as e:
        logger.error(f"Ошибка в handle_callback: {e}")
        safe_edit_message(call.message.chat.id, "Произошла ошибка. Попробуйте еще раз.")

def show_notes(message, page=0):
    try:
        if not db['notes']:
            no_notes_text = """
📭 *У вас пока нет заметок*

Создайте свою первую заметку, нажав "📝 Создать заметку" в главном меню!
"""
            keyboard = quick_markup({
                '📝 Создать заметку': {'callback_data': 'create_note'},
                '🔙 Назад': {'callback_data': 'back_to_menu'}
            })
            safe_edit_message(message.chat.id, no_notes_text, parse_mode='Markdown', reply_markup=keyboard)
            return
        
        total_notes = len(db['notes'])
        
        if page >= total_notes:
            page = 0
        elif page < 0:
            page = total_notes - 1
        
        note = db['notes'][page]
        status = note.get('completed', False)
        status_emoji = "✅" if status else "⏳"
        status_text = "Выполнено" if status else "В процессе"
        
        # Отображаем полное описание заметки
        notes_text = f"📋 *Заметка {page + 1} из {total_notes}*\n\n"
        notes_text += f"📝 **{note['title']}** {status_emoji}\n\n"
        notes_text += f"📋 *Описание:*\n{note['description']}\n\n"
        notes_text += f"📅 Создано: {note.get('date', 'Не указано')}\n"
        notes_text += f"📊 Статус: {status_text}\n"
        
        # Создаем клавиатуру с удобным расположением кнопок
        keyboard_buttons = {}
        
        # Кнопки навигации по заметкам
        if total_notes > 1:
            keyboard_buttons['⬅️ Предыдущая'] = {'callback_data': f'page_{page - 1}'}
            keyboard_buttons['Следующая ➡️'] = {'callback_data': f'page_{page + 1}'}
        
        # Кнопки управления заметкой (в отдельном ряду)
        if status:
            keyboard_buttons['❌ Отменить выполнение'] = {'callback_data': f'toggle_{page}'}
        else:
            keyboard_buttons['✅ Отметить выполненной'] = {'callback_data': f'toggle_{page}'}
        
        # Кнопка удаления (отдельно для безопасности)
        keyboard_buttons['🗑️ Удалить заметку'] = {'callback_data': f'delete_{page}'}
        
        # Кнопки общих действий
        keyboard_buttons.update({
            '📝 Создать новую': {'callback_data': 'create_note'},
            '🔍 Поиск': {'callback_data': 'search_notes'},
            '🔙 Главное меню': {'callback_data': 'back_to_menu'}
        })
        
        keyboard = quick_markup(keyboard_buttons)
        safe_edit_message(message.chat.id, notes_text, parse_mode='Markdown', reply_markup=keyboard)
    except Exception as e:
        logger.error(f"Ошибка в show_notes: {e}")
        safe_edit_message(message.chat.id, "Произошла ошибка при отображении заметок. Попробуйте еще раз.")

def view_note_details(message, note_index):
    # Теперь каждая заметка отображается полностью на своей странице,
    # поэтому просто переходим к этой заметке
    show_notes(message, page=note_index)

def delete_note(message, note_index):
    try:
        if note_index >= len(db['notes']):
            safe_edit_message(message.chat.id, "❌ Заметка не найдена")
            return
        
        note = db['notes'].pop(note_index)
        
        # Сохраняем изменения в файл
        with open('bot_data.json', 'w', encoding='utf-8') as file:
            json.dump(db, file, ensure_ascii=False, indent=4)
        
        delete_text = f"""
🗑️ *Заметка удалена!*

**{note['title']}** была успешно удалена из вашей коллекции.

💾 Изменения сохранены.
"""
        
        keyboard = quick_markup({
            '📋 К списку заметок': {'callback_data': 'my_notes'},
            '🔙 Главное меню': {'callback_data': 'back_to_menu'}
        })
        
        safe_edit_message(message.chat.id, delete_text, parse_mode='Markdown', reply_markup=keyboard)
    except Exception as e:
        logger.error(f"Ошибка в delete_note: {e}")
        safe_edit_message(message.chat.id, "Произошла ошибка при удалении заметки. Попробуйте еще раз.")

def toggle_note_status(message, note_index):
    try:
        if note_index >= len(db['notes']):
            safe_edit_message(message.chat.id, "❌ Заметка не найдена")
            return
        
        note = db['notes'][note_index]
        current_status = note.get('completed', False)
        note['completed'] = not current_status
        
        # Сохраняем изменения в файл
        with open('bot_data.json', 'w', encoding='utf-8') as file:
            json.dump(db, file, ensure_ascii=False, indent=4)
        
        # Показываем обновленную заметку с новым статусом
        show_notes(message, page=note_index)
    except Exception as e:
        logger.error(f"Ошибка в toggle_note_status: {e}")
        safe_edit_message(message.chat.id, "Произошла ошибка при изменении статуса. Попробуйте еще раз.")

def search_notes(message):
    try:
        # Удаляем сообщение пользователя
        safe_delete_message(message.chat.id, message.message_id)
        
        # Удаляем промежуточное сообщение с запросом поиска
        search_temp_id = user_messages.get(f"{message.chat.id}_search_temp")
        if search_temp_id:
            safe_delete_message(message.chat.id, search_temp_id)
            del user_messages[f"{message.chat.id}_search_temp"]
        
        query = message.text.lower()
        found_notes = []
        
        for i, note in enumerate(db['notes']):
            if query in note['title'].lower() or query in note['description'].lower():
                found_notes.append((i, note))
        
        if not found_notes:
            keyboard = quick_markup({
                '🔍 Поиск снова': {'callback_data': 'search_notes'},
                '🔙 Назад': {'callback_data': 'back_to_menu'}
            })
            # Отправляем новое сообщение с результатами поиска
            safe_send_message(message.chat.id, f"🔍 По запросу '*{message.text}*' ничего не найдено", parse_mode='Markdown', reply_markup=keyboard)
            return
        
        search_text = f"🔍 *Результаты поиска по запросу:* `{message.text}`\n\n"
        
        for i, (note_index, note) in enumerate(found_notes, 1):
            status = note.get('completed', False)
            status_emoji = "✅" if status else "⏳"
            
            description = note['description']
            if len(description) > 80:
                description = description[:80] + "..."
            
            search_text += f"*{i}. {note['title']}* {status_emoji}\n"
            search_text += f"└ {description}\n"
            search_text += f"📅 {note.get('date', 'Не указано')}\n\n"
        
        keyboard = quick_markup({
            '🔍 Поиск снова': {'callback_data': 'search_notes'},
            '🔙 Назад': {'callback_data': 'back_to_menu'}
        })
        
        # Отправляем новое сообщение с результатами поиска
        safe_send_message(message.chat.id, search_text, parse_mode='Markdown', reply_markup=keyboard)
    except Exception as e:
        logger.error(f"Ошибка в search_notes: {e}")
        safe_send_message(message.chat.id, "Произошла ошибка при поиске. Попробуйте еще раз.")

# Делаем через register_next_step_handler
def create_note(message):
    try:
        create_text = """
📝 *Создание новой заметки*

Пожалуйста, введите *название* для вашей заметки.

💡 *Советы:*
• Используйте эмодзи для лучшей организации
• Делайте названия короткими и понятными
• Пример: "🛒 Список покупок" или "📚 Книги для чтения"
"""
        # Редактируем текущее сообщение для создания заметки
        safe_edit_message(message.chat.id, create_text, parse_mode='Markdown')
        bot.register_next_step_handler(message, create_description)
    except Exception as e:
        logger.error(f"Ошибка в create_note: {e}")
        safe_edit_message(message.chat.id, "Произошла ошибка при создании заметки. Попробуйте еще раз.")

def create_description(message):
    try:
        # Удаляем сообщение пользователя
        safe_delete_message(message.chat.id, message.message_id)
        
        note_title = message.text
        
        if len(note_title) > 50:
            safe_send_message(message.chat.id, "⚠️ Название слишком длинное! Максимум 50 символов. Попробуйте еще раз:")
            bot.register_next_step_handler(message, create_description)
            return
        
        description_text = f"""
📝 *Создание заметки: "{note_title}"*

Теперь введите *описание* заметки.

💡 *Советы:*
• Опишите детали и важную информацию
• Можно использовать несколько строк
• Максимум 1000 символов
"""
        # Отправляем новое сообщение для запроса описания
        result = safe_send_message(message.chat.id, description_text, parse_mode='Markdown')
        # Сохраняем ID этого сообщения для последующего удаления
        user_messages[f"{message.chat.id}_temp"] = result.message_id
        bot.register_next_step_handler(message, lambda msg: save_note(msg, note_title))
    except Exception as e:
        logger.error(f"Ошибка в create_description: {e}")
        safe_send_message(message.chat.id, "Произошла ошибка. Попробуйте еще раз.")

def save_note(message, note_title):
    try:
        # Удаляем сообщение пользователя
        safe_delete_message(message.chat.id, message.message_id)
        
        # Удаляем промежуточное сообщение с запросом описания
        temp_message_id = user_messages.get(f"{message.chat.id}_temp")
        if temp_message_id:
            safe_delete_message(message.chat.id, temp_message_id)
            del user_messages[f"{message.chat.id}_temp"]
        
        note_description = message.text
        
        if len(note_description) > 1000:
            safe_send_message(message.chat.id, "⚠️ Описание слишком длинное! Максимум 1000 символов. Попробуйте еще раз:")
            bot.register_next_step_handler(message, lambda msg: save_note(msg, note_title))
            return
        
        # Сохраняем заметку в json с датой создания
        current_time = datetime.now().strftime("%d.%m.%Y %H:%M")
        new_note = {
            'title': note_title,
            'description': note_description,
            'date': current_time,
            'completed': False  # По умолчанию заметка не выполнена
        }
        
        db['notes'].append(new_note)
        with open('bot_data.json', 'w', encoding='utf-8') as file:
            json.dump(db, file, ensure_ascii=False, indent=4)
        
        # Красивое сообщение о сохранении
        success_text = f"""
✅ *Заметка успешно создана!*

📝 **{note_title}**
📅 Создано: {current_time}
📊 Статус: ⏳ В процессе

📋 *Описание:*
{note_description}

💾 Заметка сохранена в вашей коллекции.
"""
        
        keyboard = quick_markup({
            '📝 Создать еще': {'callback_data': 'create_note'},
            '📋 Все заметки': {'callback_data': 'my_notes'},
            '🏠 Главное меню': {'callback_data': 'back_to_menu'}
        })
        
        # Отправляем новое сообщение с результатом создания
        safe_send_message(message.chat.id, success_text, parse_mode='Markdown', reply_markup=keyboard)
    except Exception as e:
        logger.error(f"Ошибка в save_note: {e}")
        safe_send_message(message.chat.id, "Произошла ошибка при сохранении заметки. Попробуйте еще раз.")

# Функция для перезапуска бота при ошибках
def run_bot_with_restart():
    while True:
        try:
            logger.info("Запуск бота...")
            print("Bot is running...")
            bot.infinity_polling(timeout=60, long_polling_timeout=60)
        except Exception as e:
            logger.error(f"Ошибка в работе бота: {e}")
            logger.info("Перезапуск через 10 секунд...")
            time.sleep(10)

if __name__ == "__main__":
    run_bot_with_restart()