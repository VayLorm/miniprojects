from flask import Flask, render_template, request, jsonify, session
from flask_socketio import SocketIO, emit, join_room, leave_room
import sqlite3
import uuid
from datetime import datetime
import os
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
socketio = SocketIO(app, cors_allowed_origins="*")

# Создаем папку для загрузок
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Инициализация базы данных
def init_db():
    conn = sqlite3.connect('messenger.db')
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            name TEXT NOT NULL CHECK(length(name) <= 15),
            avatar TEXT,
            status TEXT DEFAULT 'offline',
            last_seen TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Таблица чатов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user1_id INTEGER,
            user2_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user1_id) REFERENCES users (id),
            FOREIGN KEY (user2_id) REFERENCES users (id)
        )
    ''')
    
    # Таблица сообщений
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER,
            sender_id INTEGER,
            content TEXT,
            message_type TEXT DEFAULT 'text',
            file_path TEXT,
            status TEXT DEFAULT 'sent',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (chat_id) REFERENCES chats (id),
            FOREIGN KEY (sender_id) REFERENCES users (id)
        )
    ''')
    
    # Таблица уведомлений
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            chat_id INTEGER,
            message_id INTEGER,
            is_read BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (chat_id) REFERENCES chats (id),
            FOREIGN KEY (message_id) REFERENCES messages (id)
        )
    ''')
    
    # Создаем тестовых пользователей, если их еще нет
    test_users = [
        ('1', '1', 'Тестовый пользователь 1'),
        ('2', '2', 'Тестовый пользователь 2')
    ]
    
    for username, password, name in test_users:
        # Проверяем, существует ли пользователь
        cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
        if not cursor.fetchone():
            # Создаем пользователя
            password_hash = generate_password_hash(password)
            cursor.execute('INSERT INTO users (username, password_hash, name) VALUES (?, ?, ?)',
                         (username, password_hash, name))
    
    conn.commit()
    conn.close()

# Регистрация пользователя
@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    name = data.get('name')
    
    if not username or not password or not name:
        return jsonify({'error': 'Username, password and name are required'}), 400
    
    if len(name) > 15:
        return jsonify({'error': 'Name must be 15 characters or less'}), 400
    
    conn = sqlite3.connect('messenger.db')
    cursor = conn.cursor()
    
    # Проверяем, существует ли пользователь
    cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
    if cursor.fetchone():
        conn.close()
        return jsonify({'error': 'User already exists'}), 400
    
    # Создаем пользователя
    password_hash = generate_password_hash(password)
    cursor.execute('INSERT INTO users (username, password_hash, name) VALUES (?, ?, ?)', (username, password_hash, name))
    user_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    session['user_id'] = user_id
    return jsonify({'user_id': user_id, 'message': 'User registered successfully'})

# Вход пользователя
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': 'Username and password are required'}), 400
    
    conn = sqlite3.connect('messenger.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT id, name, password_hash FROM users WHERE username = ?', (username,))
    user = cursor.fetchone()
    conn.close()
    
    if not user or not check_password_hash(user[2], password):
        return jsonify({'error': 'Invalid username or password'}), 401
    
    session['user_id'] = user[0]
    
    # Присоединяем пользователя к его личной комнате
    socketio.emit('join_user_room', {'user_id': user[0]})
    
    return jsonify({'user_id': user[0], 'name': user[1], 'message': 'Login successful'})

# Получение информации о текущем пользователе
@app.route('/api/me')
def get_current_user():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401
    
    conn = sqlite3.connect('messenger.db')
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, name, avatar FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    conn.close()
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    return jsonify({
        'id': user[0],
        'username': user[1],
        'name': user[2],
        'avatar': user[3]
    })

# Поиск пользователей
@app.route('/api/users/search', methods=['GET'])
def search_users():
    query = request.args.get('q', '')
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401
    
    conn = sqlite3.connect('messenger.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, username, name, avatar 
        FROM users 
        WHERE (username LIKE ? OR name LIKE ?) AND id != ?
        LIMIT 20
    ''', (f'%{query}%', f'%{query}%', user_id))
    
    users = cursor.fetchall()
    conn.close()
    
    return jsonify([{
        'id': user[0],
        'username': user[1],
        'name': user[2],
        'avatar': user[3]
    } for user in users])

# Создание чата
@app.route('/api/chats', methods=['POST'])
def create_chat():
    data = request.json
    other_user_id = data.get('user_id')
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401
    
    if not other_user_id:
        return jsonify({'error': 'User ID is required'}), 400
    
    conn = sqlite3.connect('messenger.db')
    cursor = conn.cursor()
    
    # Проверяем, существует ли уже чат между этими пользователями
    cursor.execute('''
        SELECT id FROM chats 
        WHERE (user1_id = ? AND user2_id = ?) OR (user1_id = ? AND user2_id = ?)
    ''', (user_id, other_user_id, other_user_id, user_id))
    
    chat = cursor.fetchone()
    
    if chat:
        conn.close()
        return jsonify({'chat_id': chat[0]})
    
    # Создаем новый чат
    cursor.execute('INSERT INTO chats (user1_id, user2_id) VALUES (?, ?)', (user_id, other_user_id))
    chat_id = cursor.lastrowid
    
    # Получаем информацию о пользователях для уведомления
    cursor.execute('SELECT name FROM users WHERE id = ?', (user_id,))
    user_name = cursor.fetchone()[0]
    
    conn.commit()
    conn.close()
    
    # Отправляем уведомление второму пользователю о новом чате
    socketio.emit('new_chat', {
        'chat_id': chat_id,
        'user_id': user_id,
        'user_name': user_name
    }, room=str(other_user_id))
    
    return jsonify({'chat_id': chat_id})

# Получение списка чатов пользователя
@app.route('/api/chats')
def get_chats():
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401
    
    conn = sqlite3.connect('messenger.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT DISTINCT c.id, c.created_at,
               CASE 
                   WHEN c.user1_id = ? THEN u2.name
                   ELSE u1.name
               END as other_user_name,
               CASE 
                   WHEN c.user1_id = ? THEN u2.id
                   ELSE u1.id
               END as other_user_id,
               (SELECT content FROM messages WHERE chat_id = c.id ORDER BY created_at DESC LIMIT 1) as last_message,
               (SELECT created_at FROM messages WHERE chat_id = c.id ORDER BY created_at DESC LIMIT 1) as last_message_time
        FROM chats c
        JOIN users u1 ON c.user1_id = u1.id
        JOIN users u2 ON c.user2_id = u2.id
        WHERE c.user1_id = ? OR c.user2_id = ?
        ORDER BY last_message_time DESC NULLS LAST
    ''', (user_id, user_id, user_id, user_id))
    
    chats = cursor.fetchall()
    conn.close()
    
    return jsonify([{
        'id': chat[0],
        'created_at': chat[1],
        'other_user_name': chat[2],
        'other_user_id': chat[3],
        'last_message': chat[4],
        'last_message_time': chat[5]
    } for chat in chats])

# Получение сообщений чата
@app.route('/api/chats/<int:chat_id>/messages')
def get_messages(chat_id):
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401
    
    conn = sqlite3.connect('messenger.db')
    cursor = conn.cursor()
    
    # Проверяем, что пользователь является участником чата
    cursor.execute('''
        SELECT 1 FROM chats 
        WHERE id = ? AND (user1_id = ? OR user2_id = ?)
    ''', (chat_id, user_id, user_id))
    
    if not cursor.fetchone():
        conn.close()
        return jsonify({'error': 'Access denied'}), 403
    
    # Получаем сообщения
    cursor.execute('''
        SELECT m.id, m.content, m.message_type, m.file_path, m.created_at, 
               m.sender_id, u.name as sender_name
        FROM messages m
        JOIN users u ON m.sender_id = u.id
        WHERE m.chat_id = ?
        ORDER BY m.created_at ASC
    ''', (chat_id,))
    
    messages = cursor.fetchall()
    conn.close()
    
    return jsonify([{
        'id': msg[0],
        'content': msg[1],
        'message_type': msg[2],
        'file_path': msg[3],
        'created_at': msg[4],
        'sender_id': msg[5],
        'sender_name': msg[6],
        'is_mine': msg[5] == user_id
    } for msg in messages])

# WebSocket обработчики
@socketio.on('connect')
def handle_connect():
    user_id = session.get('user_id')
    if user_id:
        join_room(str(user_id))

@socketio.on('join_user_room')
def on_join_user_room(data):
    user_id = session.get('user_id')
    if user_id:
        join_room(str(user_id))

@socketio.on('join_chat')
def on_join_chat(data):
    chat_id = data['chat_id']
    join_room(str(chat_id))
    emit('joined_chat', {'chat_id': chat_id})

@socketio.on('leave_chat')
def on_leave_chat(data):
    chat_id = data['chat_id']
    leave_room(str(chat_id))
    emit('left_chat', {'chat_id': chat_id})

@socketio.on('send_message')
def on_send_message(data):
    user_id = session.get('user_id')
    
    if not user_id:
        emit('error', {'message': 'Not authenticated'})
        return
    
    chat_id = data.get('chat_id')
    content = data.get('content')
    message_type = data.get('message_type', 'text')
    file_path = data.get('file_path')
    
    if not chat_id or (not content and not file_path):
        emit('error', {'message': 'Chat ID and content or file are required'})
        return
    
    conn = sqlite3.connect('messenger.db')
    cursor = conn.cursor()
    
    # Проверяем доступ к чату
    cursor.execute('''
        SELECT user1_id, user2_id FROM chats 
        WHERE id = ? AND (user1_id = ? OR user2_id = ?)
    ''', (chat_id, user_id, user_id))
    
    chat = cursor.fetchone()
    if not chat:
        conn.close()
        emit('error', {'message': 'Access denied'})
        return
    
    # Сохраняем сообщение
    cursor.execute('''
        INSERT INTO messages (chat_id, sender_id, content, message_type, file_path) 
        VALUES (?, ?, ?, ?, ?)
    ''', (chat_id, user_id, content, message_type, file_path))
    
    message_id = cursor.lastrowid
    
    # Получаем информацию об отправителе
    cursor.execute('SELECT name, avatar FROM users WHERE id = ?', (user_id,))
    sender = cursor.fetchone()
    
    # Создаем уведомление для другого пользователя
    other_user_id = chat[1] if chat[0] == user_id else chat[0]
    cursor.execute('''
        INSERT INTO notifications (user_id, chat_id, message_id)
        VALUES (?, ?, ?)
    ''', (other_user_id, chat_id, message_id))
    
    conn.commit()
    conn.close()
    
    # Отправляем сообщение всем участникам чата
    message_data = {
        'id': message_id,
        'chat_id': chat_id,
        'content': content,
        'message_type': message_type,
        'file_path': file_path,
        'sender_id': user_id,
        'sender_name': sender[0],
        'sender_avatar': sender[1],
        'status': 'sent',
        'created_at': datetime.now().isoformat()
    }
    
    socketio.emit('new_message', message_data, room=str(chat_id))
    
    # Отправляем уведомление другому пользователю
    socketio.emit('new_notification', {
        'chat_id': chat_id,
        'message': message_data
    }, room=str(other_user_id))

# Обновление профиля
@app.route('/api/profile', methods=['PUT'])
def update_profile():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401
    
    data = request.json
    name = data.get('name')
    avatar = data.get('avatar')
    
    if not name and not avatar:
        return jsonify({'error': 'No data to update'}), 400
    
    conn = sqlite3.connect('messenger.db')
    cursor = conn.cursor()
    
    if name:
        if len(name) > 15:
            return jsonify({'error': 'Name must be 15 characters or less'}), 400
        cursor.execute('UPDATE users SET name = ? WHERE id = ?', (name, user_id))
    
    if avatar:
        cursor.execute('UPDATE users SET avatar = ? WHERE id = ?', (avatar, user_id))
    
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Profile updated successfully'})

# Загрузка изображения
@app.route('/api/upload', methods=['POST'])
def upload_file():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        return jsonify({'file_path': f'/static/uploads/{filename}'})
    
    return jsonify({'error': 'Invalid file type'}), 400

def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Обновление статуса сообщения
@app.route('/api/messages/<int:message_id>/status', methods=['PUT'])
def update_message_status(message_id):
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401
    
    data = request.json
    status = data.get('status')
    
    if not status or status not in ['sent', 'delivered', 'read']:
        return jsonify({'error': 'Invalid status'}), 400
    
    conn = sqlite3.connect('messenger.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE messages 
        SET status = ? 
        WHERE id = ? AND chat_id IN (
            SELECT id FROM chats 
            WHERE user1_id = ? OR user2_id = ?
        )
    ''', (status, message_id, user_id, user_id))
    
    conn.commit()
    conn.close()
    
    # Отправляем уведомление об обновлении статуса
    socketio.emit('message_status_update', {
        'message_id': message_id,
        'status': status
    })
    
    return jsonify({'message': 'Status updated successfully'})

# Основные страницы
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/register')
def register_page():
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return render_template('login.html')

if __name__ == '__main__':
    init_db()
    socketio.run(app, host="0.0.0.0", debug=True)