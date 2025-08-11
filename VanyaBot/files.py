import telebot
from telebot import types
import sqlite3
from datetime import datetime
import os
from dotenv import load_dotenv
import glob
import re

# Загрузка переменных окружения
load_dotenv()

# Инициализация бота
BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID = int(os.getenv('ADMIN_ID'))
print(f"Загруженный ADMIN_ID: {ADMIN_ID}")
bot = telebot.TeleBot(BOT_TOKEN)

# Словарь для хранения состояний пользователей (только для админских действий)
user_states = {}

# Создание структуры директорий
def create_directories():
    if not os.path.exists('materials'):
        os.makedirs('materials')
    week_dirs = glob.glob('materials/week*')
    if not week_dirs:
        for i in range(1, 9):
            os.makedirs(f'materials/week{i}')

# Проверка синтаксиса материалов
def check_materials_syntax():
    week_dirs = glob.glob('materials/week*')
    for week_dir in week_dirs:
        week_number = int(week_dir.split('week')[1])
        files = os.listdir(week_dir)
        for day in range(1, 8):
            md_file = f'day_{day}.md'
            if md_file not in files:
                print(f"Информация: файл {md_file} отсутствует в директории {week_dir}")
        for file in files:
            if file.endswith('.png'):
                if not re.match(r'day_\d+_\d+\.png$', file):
                    raise ValueError(f"Неверный формат имени файла: {file} в директории {week_dir}")
                day_number = int(file.split('_')[1])
                if day_number > 7:
                    raise ValueError(f"Номер дня превышает 7 в файле: {file}")

# Инициализация базы данных
def init_db():
    conn = sqlite3.connect('bot_database.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (user_id INTEGER PRIMARY KEY,
                  username TEXT,
                  first_name TEXT,
                  last_name TEXT,
                  start_date TEXT,
                  current_day INTEGER DEFAULT 0,
                  is_active BOOLEAN DEFAULT 1)''')
    conn.commit()
    conn.close()

# Проверка регистрации пользователя
def is_user_registered(user_id):
    conn = sqlite3.connect('bot_database.db')
    c = conn.cursor()
    c.execute('SELECT is_active FROM users WHERE user_id = ?', (user_id,))
    result = c.fetchone()
    conn.close()
    return result is not None and result[0] == 1

# Обработчик команды /start
@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    if not is_user_registered(user_id):
        bot.reply_to(message, "Извините, но вы не зарегистрированы в системе. Пожалуйста, обратитесь к администратору.")
        return
    
    conn = sqlite3.connect('bot_database.db')
    c = conn.cursor()
    c.execute('SELECT start_date FROM users WHERE user_id = ?', (user_id,))
    result = c.fetchone()
    
    if result is None:
        current_date = datetime.now().strftime('%Y-%m-%d')
        c.execute('INSERT INTO users (user_id, username, first_name, last_name, start_date) VALUES (?, ?, ?, ?, ?)',
                 (user_id, message.from_user.username, message.from_user.first_name, 
                  message.from_user.last_name, current_date))
        conn.commit()
    
    conn.close()
    show_main_menu(message)

# Показ главного меню
def show_main_menu(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    materials_btn = types.KeyboardButton('📚 Материалы')
    markup.add(materials_btn)
    bot.send_message(message.chat.id, 
                    "Добро пожаловать в систему обучения! Выберите действие:",
                    reply_markup=markup)

# Обработчик текстовых сообщений
@bot.message_handler(func=lambda message: True)
def handle_messages(message):
    user_id = message.from_user.id
    if not is_user_registered(user_id):
        bot.reply_to(message, "Извините, но вы не зарегистрированы в системе. Пожалуйста, обратитесь к администратору.")
        return
    
    if message.text == '/admin' and user_id == ADMIN_ID:
        admin_panel(message)
    elif message.text == '📚 Материалы':
        show_materials(message)
    else:
        bot.reply_to(message, "Пожалуйста, используйте кнопки меню для навигации.")

# Генерация inline-кнопок для переключения дней
def get_day_navigation(chat_id, message_id, current_week, current_day_shown, total_photos):
    markup = types.InlineKeyboardMarkup()
    buttons = []
    
    if current_day_shown > 1:
        buttons.append(types.InlineKeyboardButton('⬅️', callback_data=f"prev_{chat_id}_{message_id}_{current_week}_{current_day_shown}"))
    
    if total_photos > 1:
        buttons.append(types.InlineKeyboardButton('📸', callback_data=f"more_{chat_id}_{message_id}_{current_week}_{current_day_shown}"))
    
    if current_day_shown < 7:
        buttons.append(types.InlineKeyboardButton('➡️', callback_data=f"next_{chat_id}_{message_id}_{current_week}_{current_day_shown}"))
    
    markup.row(*buttons)
    return markup

# Показ материалов с навигацией
def show_materials(message):
    user_id = message.from_user.id
    conn = sqlite3.connect('bot_database.db')
    c = conn.cursor()
    
    c.execute('SELECT current_day FROM users WHERE user_id = ?', (user_id,))
    current_day = c.fetchone()[0]
    current_day = 1 if current_day == 0 else current_day
    
    current_week = (current_day - 1) // 7 + 1
    week_dir = f'materials\\week{current_week}'
    if not os.path.exists(week_dir):
        bot.reply_to(message, "Материалы для текущей недели пока не доступны.")
        conn.close()
        return
    
    # Показываем первый день по умолчанию
    show_day_materials(message.chat.id, week_dir, 1, current_week)
    conn.close()

# Отправка или редактирование материалов конкретного дня
def show_day_materials(chat_id, week_dir, day, current_week, message_id=None):
    md_file = f'{week_dir}\\day_{day}.md'
    md_text = ""
    if os.path.exists(md_file):
        with open(md_file, 'r', encoding='utf-8') as f:
            md_text = f.read().strip()
    
    day_files = sorted(glob.glob(f'{week_dir}\\day_{day}_*.png'))
    total_photos = len(day_files)
    
    if not day_files and not md_text:
        if message_id:
            bot.edit_message_text(chat_id=chat_id, message_id=message_id,
                                text=f"Материалы для дня {day} отсутствуют.",
                                reply_markup=get_day_navigation(chat_id, message_id, current_week, day, total_photos))
        else:
            sent_message = bot.send_message(chat_id, f"Материалы для дня {day} отсутствуют.",
                                          reply_markup=get_day_navigation(chat_id, 0, current_week, day, total_photos))
            bot.edit_message_reply_markup(chat_id, sent_message.message_id,
                                        reply_markup=get_day_navigation(chat_id, sent_message.message_id, current_week, day, total_photos))
        return
    
    # Отправляем только первую фотографию
    with open(day_files[0], 'rb') as photo:
        if message_id:
            bot.edit_message_media(
                media=types.InputMediaPhoto(photo.read(), caption=f"День {day}:\n{md_text}"),
                chat_id=chat_id, message_id=message_id,
                reply_markup=get_day_navigation(chat_id, message_id, current_week, day, total_photos)
            )
        else:
            sent_message = bot.send_photo(
                chat_id, photo.read(), caption=f"День {day}:\n{md_text}",
                reply_markup=get_day_navigation(chat_id, 0, current_week, day, total_photos)
            )
            bot.edit_message_reply_markup(chat_id, sent_message.message_id,
                                        reply_markup=get_day_navigation(chat_id, sent_message.message_id, current_week, day, total_photos))

# Показ остальных фотографий
def show_more_photos(chat_id, orig_message_id, week_dir, day):
    day_files = sorted(glob.glob(f'{week_dir}\\day_{day}_*.png'))
    if len(day_files) <= 1:
        bot.send_message(chat_id, "Больше фотографий для этого дня нет.")
        return
    
    media_group = []
    for file_path in day_files[1:]:  # Пропускаем первую, уже отправленную
        with open(file_path, 'rb') as photo:
            media_group.append(types.InputMediaPhoto(photo.read()))
    
    # Извлекаем week из week_dir
    week = int(week_dir.split('week')[1])
    
    # Добавляем кнопку "Скрыть" с передачей списка message_id, включая ID сообщения с кнопкой
    sent_messages = bot.send_media_group(chat_id, media_group)
    more_ids = [str(msg.message_id) for msg in sent_messages]
    
    markup = types.InlineKeyboardMarkup()
    hide_message = bot.send_message(chat_id, "Остальные фотографии:", reply_markup=markup)
    more_ids.append(str(hide_message.message_id))  # Добавляем ID сообщения с кнопкой
    more_ids_str = ','.join(more_ids)
    
    markup.add(types.InlineKeyboardButton('🙈 Скрыть', callback_data=f"hide_{chat_id}_{orig_message_id}_{more_ids_str}_{week}_{day}"))
    bot.edit_message_reply_markup(chat_id, hide_message.message_id, reply_markup=markup)

# Обработчик переключения дней и показа/скрытия дополнительных фото
@bot.callback_query_handler(func=lambda call: call.data.startswith(('prev_', 'next_', 'more_', 'hide_')))
def handle_navigation(call):
    if not is_user_registered(call.from_user.id):
        bot.answer_callback_query(call.id, "Вы не зарегистрированы.")
        return
    
    parts = call.data.split('_')
    action = parts[0]
    
    if action == 'hide':
        try:
            chat_id = int(parts[1])
            orig_message_id = int(parts[2])
            more_ids = parts[3].split(',')
            week = int(parts[4])
            day = int(parts[5])
            for msg_id in more_ids:
                try:
                    bot.delete_message(chat_id, int(msg_id))
                except:
                    pass
            bot.answer_callback_query(call.id, "Фотографии скрыты")
        except (ValueError, IndexError) as e:
            print(f"Ошибка в hide callback: {call.data}, {e}")
            bot.answer_callback_query(call.id, "Произошла ошибка при скрытии фотографий.")
        return
    
    # Обработка prev_, next_, more_
    try:
        chat_id, message_id, week, day = map(int, parts[1:5])
    except (ValueError, IndexError) as e:
        print(f"Ошибка в callback: {call.data}, {e}")
        bot.answer_callback_query(call.id, "Некорректный запрос.")
        return
    
    week_dir = f'materials\\week{week}'
    
    if action == 'more':
        show_more_photos(chat_id, message_id, week_dir, day)
        bot.answer_callback_query(call.id, "Показаны остальные фотографии")
        return
    
    new_day = day - 1 if action == 'prev' else day + 1
    if new_day < 1 or new_day > 7:
        bot.answer_callback_query(call.id, "Достигнут предел недели")
        return
    
    show_day_materials(chat_id, week_dir, new_day, week, message_id)
    bot.answer_callback_query(call.id)

# Админ-панель
@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "У вас нет доступа к панели администратора.")
        return
    
    markup = types.InlineKeyboardMarkup()
    add_user_btn = types.InlineKeyboardButton('➕ Добавить пользователя', callback_data='add_user')
    next_day_btn = types.InlineKeyboardButton('📅 Следующий день для всех', callback_data='next_day_all')
    list_users_btn = types.InlineKeyboardButton('👥 Список пользователей', callback_data='list_users')
    back_btn = types.InlineKeyboardButton('🔙 Назад', callback_data='back')
    markup.add(add_user_btn, next_day_btn)
    markup.add(list_users_btn, back_btn)
    
    bot.send_message(message.chat.id, 
                    "Панель администратора. Выберите действие:",
                    reply_markup=markup)

# Обработчик callback-запросов админ-панели
@bot.callback_query_handler(func=lambda call: not call.data.startswith(('prev_', 'next_', 'more_', 'hide_')))
def callback_query(call):
    if call.from_user.id != ADMIN_ID:
        bot.answer_callback_query(call.id, "У вас нет доступа к этой функции.")
        return
    
    if call.data == 'add_user':
        bot.send_message(call.message.chat.id, "Введите ID пользователя для добавления:")
        user_states[call.from_user.id] = 'waiting_user_id'
    elif call.data == 'next_day_all':
        next_day_for_all(call.message)
        bot.answer_callback_query(call.id, "День обновлён для всех пользователей.")
    elif call.data == 'list_users':
        show_users_list(call.message)
    elif call.data == 'back':
        show_main_menu(call.message)

# Показ списка пользователей
def show_users_list(message):
    conn = sqlite3.connect('bot_database.db')
    c = conn.cursor()
    c.execute('SELECT user_id, username, first_name, last_name, current_day FROM users WHERE is_active = 1')
    users = c.fetchall()
    conn.close()
    
    if not users:
        bot.send_message(message.chat.id, "Активных пользователей нет.")
        return
    
    response = "Список активных пользователей:\n"
    for user_id, username, first_name, last_name, current_day in users:
        name = username or first_name or last_name or "Без имени"
        response += f"ID: {user_id}, Имя: {name}, Текущий день: {current_day}\n"
    
    bot.send_message(message.chat.id, response)

# Добавление пользователя
@bot.message_handler(func=lambda message: message.from_user.id == ADMIN_ID and user_states.get(message.from_user.id) == 'waiting_user_id')
def add_user_step1(message):
    try:
        new_user_id = int(message.text)
        conn = sqlite3.connect('bot_database.db')
        c = conn.cursor()
        
        c.execute('SELECT user_id FROM users WHERE user_id = ?', (new_user_id,))
        if c.fetchone():
            bot.reply_to(message, "Этот пользователь уже зарегистрирован.")
        else:
            try:
                user_info = bot.get_chat(new_user_id)
                username = user_info.username
                first_name = user_info.first_name
                last_name = user_info.last_name
            except:
                username, first_name, last_name = None, None, None
            
            current_date = datetime.now().strftime('%Y-%m-%d')
            c.execute('INSERT INTO users (user_id, username, first_name, last_name, start_date, is_active) VALUES (?, ?, ?, ?, ?, 1)',
                     (new_user_id, username, first_name, last_name, current_date))
            conn.commit()
            bot.reply_to(message, "Пользователь успешно добавлен!")
        
        conn.close()
        user_states.pop(message.from_user.id)
    except ValueError:
        bot.reply_to(message, "Пожалуйста, отправьте корректный ID пользователя (только цифры).")
    except telebot.apihelper.ApiTelegramException:
        bot.reply_to(message, "Не удалось получить данные пользователя. Возможно, он не начинал общение с ботом.")

# Перевод всех пользователей на следующий день
def next_day_for_all(message):
    conn = sqlite3.connect('bot_database.db')
    c = conn.cursor()
    
    c.execute('SELECT user_id, current_day FROM users WHERE is_active = 1')
    users = c.fetchall()
    
    for user_id, current_day in users:
        new_day = current_day + 1 if current_day else 1
        if new_day % 7 == 0:
            new_day += 1  # Переход на начало следующей недели
        
        c.execute('UPDATE users SET current_day = ? WHERE user_id = ?', (new_day, user_id))
    
    conn.commit()
    conn.close()
    bot.send_message(message.chat.id, "Все пользователи переведены на следующий день!")

# Регистрация администратора
def register_admin():
    conn = sqlite3.connect('bot_database.db')
    c = conn.cursor()
    c.execute('SELECT user_id FROM users WHERE user_id = ?', (ADMIN_ID,))
    if not c.fetchone():
        c.execute('INSERT INTO users (user_id, is_active) VALUES (?, 1)', (ADMIN_ID,))
        conn.commit()
        print(f"Администратор (ID: {ADMIN_ID}) успешно зарегистрирован")
    conn.close()

# Инициализация и запуск
init_db()
register_admin()
create_directories()
try:
    check_materials_syntax()
except ValueError as e:
    print(f"Ошибка в структуре материалов: {e}")
    exit(1)

if __name__ == '__main__':
    bot.polling(none_stop=True)