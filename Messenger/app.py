from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import uuid
from datetime import datetime, timedelta
import json
import re
import html
import os
from config import config
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

# Создание приложения с конфигурацией
app = Flask(__name__)
config_name = os.environ.get('FLASK_ENV', 'development')
app.config.from_object(config[config_name])

socketio = SocketIO(app, cors_allowed_origins=app.config['CORS_ORIGINS'])

# Rate limiting
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=[app.config['RATELIMIT_DEFAULT']]
)

# SQLAlchemy setup
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///messenger.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# Модели
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    online = db.Column(db.Boolean, default=False)
    # profile fields
    display_name = db.Column(db.String(50))
    avatar_url = db.Column(db.String(256))
    status = db.Column(db.String(100))
    # отношения
    messages_sent = db.relationship('Message', backref='sender', lazy='dynamic')

class Chat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    is_group = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # Для ЛС: ровно 2 участника, для группы: много
    users = db.relationship('User', secondary='chat_user', backref='chats')
    messages = db.relationship('Message', backref='chat', lazy='dynamic')

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    chat_id = db.Column(db.Integer, db.ForeignKey('chat.id'), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    is_edited = db.Column(db.Boolean, default=False)
    is_deleted = db.Column(db.Boolean, default=False)

# Таблица для связи пользователей и чатов (многие-ко-многим)
from sqlalchemy import Table
chat_user = db.Table('chat_user',
    db.Column('chat_id', db.Integer, db.ForeignKey('chat.id'), primary_key=True),
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True)
)

# Конфигурация безопасности из config
MAX_MESSAGE_LENGTH = app.config['MAX_MESSAGE_LENGTH']
MAX_USERNAME_LENGTH = app.config['MAX_USERNAME_LENGTH']
MAX_PASSWORD_LENGTH = 128
MIN_PASSWORD_LENGTH = 6
MAX_MESSAGES_PER_MINUTE = app.config['MAX_MESSAGES_PER_MINUTE']
MAX_USERS = app.config['MAX_USERS']

def login_required(f):
    """Декоратор для проверки аутентификации"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('index'))
        user = User.query.get(session.get('user_id'))
        if not user:
            session.clear()
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def sanitize_input(text, max_length=MAX_MESSAGE_LENGTH):
    """Очистка и валидация входных данных"""
    if not text or not isinstance(text, str):
        return ""
    
    # Ограничение длины
    if len(text) > max_length:
        text = text[:max_length]
    
    # Экранирование HTML
    text = html.escape(text.strip())
    
    # Удаление потенциально опасных символов
    text = re.sub(r'<script.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)
    text = re.sub(r'on\w+\s*=', '', text, flags=re.IGNORECASE)
    
    return text

def is_spam(user_id):
    """Проверка на спам"""
    current_time = datetime.utcnow()
    user = User.query.get(user_id)
    if not user:
        return True
    
    # Проверяем последние сообщения за минуту
    recent_messages = Message.query.filter(
        Message.sender_id == user_id,
        Message.timestamp >= current_time - timedelta(minutes=1)
    ).count()
    
    return recent_messages >= MAX_MESSAGES_PER_MINUTE

@app.route('/')
def index():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            return redirect(url_for('chat'))
    return render_template('index.html')

@app.route('/chat')
@login_required
def chat():
    user = User.query.get(session['user_id'])
    return render_template('chat.html', username=user.username)

@app.route('/logout')
def logout():
    user_id = session.get('user_id')
    if user_id:
        user = User.query.get(user_id)
        if user:
            user.online = False
            user.last_seen = datetime.utcnow()
            db.session.commit()
    
    session.clear()
    return redirect(url_for('index'))

@app.route('/api/register', methods=['POST'])
@limiter.limit("5 per minute")
def register():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Неверный формат данных'}), 400
    
    username = sanitize_input(data.get('username', ''), MAX_USERNAME_LENGTH)
    password = data.get('password', '')
    
    if not username:
        return jsonify({'error': 'Имя пользователя не может быть пустым'}), 400
    if len(username) < 2:
        return jsonify({'error': 'Имя пользователя должно содержать минимум 2 символа'}), 400
    if len(username) > MAX_USERNAME_LENGTH:
        return jsonify({'error': f'Имя пользователя не может превышать {MAX_USERNAME_LENGTH} символов'}), 400
    if not re.match(r'^[a-zA-Zа-яА-Я0-9_\-\s]+$', username):
        return jsonify({'error': 'Имя пользователя содержит недопустимые символы'}), 400
    
    # Проверяем существование пользователя в БД
    existing_user = User.query.filter_by(username=username).first()
    if existing_user:
        return jsonify({'error': 'Пользователь с таким именем уже существует'}), 400
    
    # Проверяем лимит пользователей
    user_count = User.query.count()
    if user_count >= MAX_USERS:
        return jsonify({'error': 'Достигнут лимит пользователей'}), 503
    
    if not password or not isinstance(password, str):
        return jsonify({'error': 'Пароль не может быть пустым'}), 400
    if len(password) < MIN_PASSWORD_LENGTH:
        return jsonify({'error': f'Пароль должен содержать минимум {MIN_PASSWORD_LENGTH} символов'}), 400
    if len(password) > MAX_PASSWORD_LENGTH:
        return jsonify({'error': f'Пароль не может превышать {MAX_PASSWORD_LENGTH} символов'}), 400
    
    # Создаем нового пользователя
    new_user = User(
        username=username,
        password_hash=generate_password_hash(password),
        display_name=username,
        online=True,
        last_seen=datetime.utcnow()
    )
    
    db.session.add(new_user)
    db.session.commit()
    
    session.permanent = True
    session['user_id'] = new_user.id
    session['username'] = new_user.username
    
    return jsonify({'success': True, 'user_id': new_user.id})

@app.route('/api/login', methods=['POST'])
@limiter.limit("10 per minute")
def login():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Неверный формат данных'}), 400
    
    username = sanitize_input(data.get('username', ''), MAX_USERNAME_LENGTH)
    password = data.get('password', '')
    
    if not username or not password:
        return jsonify({'error': 'Имя пользователя и пароль обязательны'}), 400
    
    user = User.query.filter_by(username=username).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({'error': 'Неверные имя пользователя или пароль'}), 401
    
    # Обновляем статус пользователя
    user.online = True
    user.last_seen = datetime.utcnow()
    db.session.commit()
    
    session.permanent = True
    session['user_id'] = user.id
    session['username'] = user.username
    
    return jsonify({'success': True, 'user_id': user.id})

@app.route('/api/messages')
@login_required
def get_messages():
    # Пока возвращаем сообщения из общего чата (для совместимости)
    messages = Message.query.filter_by(chat_id=1).order_by(Message.timestamp.desc()).limit(50).all()
    return jsonify([{
        'id': msg.id,
        'user_id': msg.sender_id,
        'username': msg.sender.username,
        'content': msg.content,
        'timestamp': msg.timestamp.isoformat(),
        'room': 'general'
    } for msg in reversed(messages)])

@socketio.on('connect')
def on_connect():
    if 'user_id' in session:
        user_id = session['user_id']
        user = User.query.get(user_id)
        if user:
            user.online = True
            user.last_seen = datetime.utcnow()
            db.session.commit()
            
            # Подключаемся к общему чату
            join_room('general')
            
            # Подключаемся ко всем чатам пользователя
            for chat in user.chats:
                join_room(f'chat_{chat.id}')
            
            # Уведомляем о подключении
            emit('user_joined', {
                'username': user.username,
                'online_count': User.query.filter_by(online=True).count()
            }, room='general')

@socketio.on('disconnect')
def on_disconnect():
    if 'user_id' in session:
        user_id = session['user_id']
        user = User.query.get(user_id)
        if user:
            user.online = False
            user.last_seen = datetime.utcnow()
            db.session.commit()
            
            # Покидаем общий чат
            leave_room('general')
            
            # Покидаем все чаты пользователя
            for chat in user.chats:
                leave_room(f'chat_{chat.id}')
            
            # Уведомляем об отключении
            emit('user_left', {
                'username': user.username,
                'online_count': User.query.filter_by(online=True).count()
            }, room='general')

@socketio.on('join_chat')
def on_join_chat(data):
    """Подключение к конкретному чату"""
    if 'user_id' not in session:
        return
    
    chat_id = data.get('chat_id')
    if not chat_id:
        return
    
    user_id = session['user_id']
    user = User.query.get(user_id)
    chat = Chat.query.get(chat_id)
    
    if user and chat and user in chat.users:
        join_room(f'chat_{chat_id}')
        emit('joined_chat', {'chat_id': chat_id})

@socketio.on('leave_chat')
def on_leave_chat(data):
    """Покидание конкретного чата"""
    if 'user_id' not in session:
        return
    
    chat_id = data.get('chat_id')
    if chat_id:
        leave_room(f'chat_{chat_id}')

@socketio.on('send_message')
def handle_message(data):
    if 'user_id' not in session:
        return
    
    user_id = session['user_id']
    user = User.query.get(user_id)
    
    if not user:
        return
    
    # Проверка на спам
    if is_spam(user_id):
        emit('error', {'message': 'Слишком много сообщений. Подождите немного.'})
        return
    
    # Валидация сообщения
    if not data or 'message' not in data:
        return
    
    content = sanitize_input(data['message'])
    
    if not content:
        return
    
    # Проверка на повторяющиеся символы (спам)
    if len(set(content)) < 3 and len(content) > 10:
        emit('error', {'message': 'Сообщение содержит слишком много повторяющихся символов'})
        return
    
    # Определяем, в какой чат отправляется сообщение
    chat_id = data.get('chat_id')
    
    if chat_id:
        # Отправка в конкретный чат
        chat = Chat.query.get(chat_id)
        if not chat or user not in chat.users:
            emit('error', {'message': 'Чат не найден'})
            return
        
        # Создаем сообщение
        message = Message(
            chat_id=chat_id,
            sender_id=user_id,
            content=content
        )
        
        db.session.add(message)
        db.session.commit()
        
        # Отправляем сообщение в комнату чата
        emit('new_message', {
            'id': message.id,
            'chat_id': chat_id,
            'user_id': user_id,
            'username': user.username,
            'content': content,
            'timestamp': message.timestamp.isoformat()
        }, room=f'chat_{chat_id}')
    else:
        # Отправка в общий чат (для совместимости)
        general_chat = Chat.query.filter_by(is_group=True).first()
        if not general_chat:
            general_chat = Chat(is_group=True)
            db.session.add(general_chat)
            db.session.commit()
        
        # Создаем сообщение
        message = Message(
            chat_id=general_chat.id,
            sender_id=user_id,
            content=content
        )
        
        db.session.add(message)
        db.session.commit()
        
        # Отправляем сообщение через WebSocket
        emit('new_message', {
            'id': message.id,
            'user_id': user_id,
            'username': user.username,
            'content': content,
            'timestamp': message.timestamp.isoformat(),
            'room': 'general'
        }, room='general')

@socketio.on('typing')
def handle_typing(data):
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            chat_id = data.get('chat_id')
            if chat_id:
                # Отправляем индикатор печати в конкретный чат
                emit('user_typing', {
                    'username': user.username,
                    'typing': data.get('typing', False)
                }, room=f'chat_{chat_id}', include_self=False)
            else:
                # Отправляем в общий чат (для совместимости)
                emit('user_typing', {
                    'username': user.username,
                    'typing': data.get('typing', False)
                }, room='general', include_self=False)

# Очистка неактивных пользователей
def cleanup_inactive_users():
    """Удаление пользователей, неактивных более 24 часов"""
    current_time = datetime.utcnow()
    inactive_users = User.query.filter(
        User.last_seen <= current_time - timedelta(hours=24)
    ).all()
    
    for user in inactive_users:
        db.session.delete(user)
    
    db.session.commit()

@app.route('/api/users/search')
@login_required
def search_users():
    """Поиск пользователей по имени"""
    query = request.args.get('q', '').strip()
    if not query or len(query) < 2:
        return jsonify([])
    
    current_user_id = session['user_id']
    users = User.query.filter(
        User.username.ilike(f'%{query}%'),
        User.id != current_user_id
    ).limit(10).all()
    
    return jsonify([{
        'id': user.id,
        'username': user.username,
        'display_name': user.display_name or user.username,
        'online': user.online,
        'avatar_url': user.avatar_url
    } for user in users])

@app.route('/api/chats')
@login_required
def get_user_chats():
    """Получение списка чатов пользователя"""
    current_user_id = session['user_id']
    current_user = User.query.get(current_user_id)
    
    # Получаем все чаты пользователя
    user_chats = current_user.chats
    
    chat_list = []
    for chat in user_chats:
        # Получаем последнее сообщение
        last_message = chat.messages.order_by(Message.timestamp.desc()).first()
        
        # Для ЛС получаем собеседника
        if not chat.is_group:
            other_user = next(u for u in chat.users if u.id != current_user_id)
            chat_name = other_user.display_name or other_user.username
            chat_avatar = other_user.avatar_url
        else:
            chat_name = f"Группа {chat.id}"  # Пока просто ID, потом добавим название
            chat_avatar = None
        
        chat_list.append({
            'id': chat.id,
            'name': chat_name,
            'avatar_url': chat_avatar,
            'is_group': chat.is_group,
            'last_message': {
                'content': last_message.content if last_message else '',
                'timestamp': last_message.timestamp.isoformat() if last_message else None,
                'sender': last_message.sender.username if last_message else None
            } if last_message else None
        })
    
    return jsonify(chat_list)

@app.route('/api/chats/<int:chat_id>/messages')
@login_required
def get_chat_messages(chat_id):
    """Получение сообщений конкретного чата"""
    current_user_id = session['user_id']
    current_user = User.query.get(current_user_id)
    
    # Проверяем, что пользователь участвует в чате
    chat = Chat.query.get(chat_id)
    if not chat or current_user not in chat.users:
        return jsonify({'error': 'Чат не найден'}), 404
    
    # Получаем сообщения чата
    messages = chat.messages.order_by(Message.timestamp.desc()).limit(50).all()
    
    return jsonify([{
        'id': msg.id,
        'user_id': msg.sender_id,
        'username': msg.sender.username,
        'content': msg.content,
        'timestamp': msg.timestamp.isoformat(),
        'is_edited': msg.is_edited,
        'is_deleted': msg.is_deleted
    } for msg in reversed(messages)])

@app.route('/api/chats/create', methods=['POST'])
@login_required
def create_chat():
    """Создание нового чата (ЛС или группы)"""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Неверный формат данных'}), 400
    
    current_user_id = session['user_id']
    current_user = User.query.get(current_user_id)
    
    is_group = data.get('is_group', False)
    user_ids = data.get('user_ids', [])
    
    if is_group:
        # Создание группового чата
        if not user_ids:
            return jsonify({'error': 'Укажите участников группы'}), 400
        
        # Добавляем текущего пользователя к участникам
        if current_user_id not in user_ids:
            user_ids.append(current_user_id)
        
        # Получаем пользователей
        users = User.query.filter(User.id.in_(user_ids)).all()
        if len(users) < 2:
            return jsonify({'error': 'Группа должна содержать минимум 2 участника'}), 400
        
        # Создаем групповой чат
        new_chat = Chat(is_group=True)
        new_chat.users = users
        db.session.add(new_chat)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'chat_id': new_chat.id,
            'is_group': True
        })
    else:
        # Создание ЛС
        if len(user_ids) != 1:
            return jsonify({'error': 'ЛС может быть только между двумя пользователями'}), 400
        
        other_user_id = user_ids[0]
        if other_user_id == current_user_id:
            return jsonify({'error': 'Нельзя создать ЛС с самим собой'}), 400
        
        other_user = User.query.get(other_user_id)
        if not other_user:
            return jsonify({'error': 'Пользователь не найден'}), 404
        
        # Проверяем, существует ли уже ЛС между этими пользователями
        existing_chat = db.session.query(Chat).join(chat_user).filter(
            Chat.is_group == False,
            chat_user.c.user_id == current_user_id
        ).join(chat_user).filter(
            chat_user.c.user_id == other_user_id
        ).first()
        
        if existing_chat:
            return jsonify({
                'success': True,
                'chat_id': existing_chat.id,
                'is_group': False,
                'already_exists': True
            })
        
        # Создаем новый ЛС
        new_chat = Chat(is_group=False)
        new_chat.users = [current_user, other_user]
        db.session.add(new_chat)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'chat_id': new_chat.id,
            'is_group': False
        })

@app.route('/api/chats/<int:chat_id>/send', methods=['POST'])
@login_required
def send_message_to_chat(chat_id):
    """Отправка сообщения в конкретный чат"""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Неверный формат данных'}), 400
    
    current_user_id = session['user_id']
    current_user = User.query.get(current_user_id)
    
    # Проверяем, что пользователь участвует в чате
    chat = Chat.query.get(chat_id)
    if not chat or current_user not in chat.users:
        return jsonify({'error': 'Чат не найден'}), 404
    
    content = sanitize_input(data.get('message', ''))
    if not content:
        return jsonify({'error': 'Сообщение не может быть пустым'}), 400
    
    # Проверка на спам
    if is_spam(current_user_id):
        return jsonify({'error': 'Слишком много сообщений. Подождите немного.'}), 429
    
    # Создаем сообщение
    message = Message(
        chat_id=chat_id,
        sender_id=current_user_id,
        content=content
    )
    
    db.session.add(message)
    db.session.commit()
    
    # Отправляем сообщение через WebSocket
    socketio.emit('new_message', {
        'id': message.id,
        'chat_id': chat_id,
        'user_id': current_user_id,
        'username': current_user.username,
        'content': content,
        'timestamp': message.timestamp.isoformat()
    }, room=f'chat_{chat_id}')
    
    return jsonify({
        'success': True,
        'message_id': message.id
    })

if __name__ == '__main__':
    # Создаем таблицы при первом запуске
    with app.app_context():
        db.create_all()
        
        # Создаем общий чат если его нет
        general_chat = Chat.query.filter_by(is_group=True).first()
        if not general_chat:
            general_chat = Chat(is_group=True)
            db.session.add(general_chat)
            db.session.commit()
    
    # Запускаем очистку каждые 6 часов
    import threading
    import time
    
    def cleanup_loop():
        while True:
            time.sleep(21600)  # 6 часов
            with app.app_context():
                cleanup_inactive_users()
    
    cleanup_thread = threading.Thread(target=cleanup_loop, daemon=True)
    cleanup_thread.start()
    
    debug_mode = app.config.get('DEBUG', False)
    socketio.run(app, debug=debug_mode, host='0.0.0.0', port=5000)