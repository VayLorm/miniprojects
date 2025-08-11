# app.py
from flask import Flask, render_template, request, session, redirect, url_for, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import re

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'
socketio = SocketIO(app)

@app.route('/get_online_users')
def get_online_users():
    if 'user_id' not in session:
        return jsonify([]), 401  # Возвращаем пустой список, если пользователь не авторизован
    conn = sqlite3.connect('messenger.db')
    c = conn.cursor()
    c.execute('SELECT username FROM users WHERE online = 1')
    users = [row[0] for row in c.fetchall()]
    conn.close()
    return jsonify(users)  # Возвращаем список имен пользователей в формате JSON

@app.route('/logout')
def logout():
    if 'user_id' in session:
        conn = sqlite3.connect('messenger.db')
        c = conn.cursor()
        c.execute('UPDATE users SET online = 0 WHERE id = ?', (session['user_id'],))
        conn.commit()
        conn.close()
    session.pop('username', None)
    session.pop('user_id', None)
    return redirect(url_for('login'))

# Инициализация базы данных
def init_db():
    conn = sqlite3.connect('messenger.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, online INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS messages 
                 (id INTEGER PRIMARY KEY, sender_id INTEGER, room_id INTEGER, 
                  message TEXT, timestamp TEXT, is_group INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS rooms 
                 (id INTEGER PRIMARY KEY, name TEXT, is_group INTEGER DEFAULT 0, creator_id INTEGER)''')
    c.execute('''CREATE TABLE IF NOT EXISTS room_users 
                 (room_id INTEGER, user_id INTEGER)''')
    conn.commit()
    conn.close()

init_db()

# Проверка сложности пароля
def check_password_strength(password):
    if len(password) < 8:
        return False, "Пароль должен содержать минимум 8 символов"
    if not re.search(r"[A-Z]", password):
        return False, "Пароль должен содержать заглавную букву"
    if not re.search(r"[0-9]", password):
        return False, "Пароль должен содержать цифру"
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};:,.<>/?\\|`~]", password):
        return False, "Пароль должен содержать специальный символ"
    return True, ""

# Роуты
@app.route('/')
def index():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('messenger.db')
    c = conn.cursor()
    try:
        # Получаем всех пользователей, кроме текущего
        c.execute('''
            SELECT id, username 
            FROM users 
            WHERE id != ? 
            ORDER BY username
        ''', (session['user_id'],))
        users = c.fetchall()
        
        # Получаем группы пользователя
        c.execute('''
            SELECT r.id, r.name, r.creator_id 
            FROM rooms r 
            JOIN room_users ru ON r.id = ru.room_id 
            WHERE ru.user_id = ? AND r.is_group = 1
        ''', (session['user_id'],))
        groups = c.fetchall()
        
        return render_template('index.html', users=users, groups=groups)
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return "Database error", 500
    finally:
        conn.close()

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].lower()  # Приводим к нижнему регистру
        password = request.form['password']
        
        conn = sqlite3.connect('messenger.db')
        c = conn.cursor()
        c.execute('SELECT * FROM users WHERE LOWER(username) = ?', (username,))  # Сравниваем в нижнем регистре
        user = c.fetchone()
        
        if not user:
            return jsonify({
                'status': 'error',
                'message': 'Пользователь не найден',
                'type': 'warning'
            }), 401
            
        if not check_password_hash(user[2], password):
            return jsonify({
                'status': 'error',
                'message': 'Неверный пароль',
                'type': 'error'
            }), 401
            
        session['username'] = user[1]  # Сохраняем оригинальный username
        session['user_id'] = user[0]
        c.execute('UPDATE users SET online = 1 WHERE id = ?', (user[0],))
        conn.commit()
        conn.close()
        
        return jsonify({
            'status': 'success',
            'message': 'Успешный вход',
            'redirect': url_for('index'),
            'type': 'success'
        })
        
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].lower()  # Приводим к нижнему регистру
        password = request.form['password']
        
        is_strong, message = check_password_strength(password)
        if not is_strong:
            return jsonify({
                'status': 'error',
                'message': message,
                'type': 'warning'
            }), 400
            
        conn = sqlite3.connect('messenger.db')
        c = conn.cursor()
        try:
            # Проверяем существование пользователя (case-insensitive)
            c.execute('SELECT * FROM users WHERE LOWER(username) = ?', (username,))
            if c.fetchone():
                return jsonify({
                    'status': 'error',
                    'message': 'Пользователь уже существует',
                    'type': 'error'
                }), 400

            c.execute('INSERT INTO users (username, password) VALUES (?, ?)',
                     (username, generate_password_hash(password)))
            conn.commit()
            return jsonify({
                'status': 'success',
                'message': 'Регистрация успешна!',
                'redirect': url_for('login'),
                'type': 'success'
            })
        except sqlite3.Error as e:
            return jsonify({
                'status': 'error',
                'message': 'Ошибка при регистрации: ' + str(e),
                'type': 'error'
            }), 400
        finally:
            conn.close()
            
    return render_template('register.html')

@app.route('/get_history/<int:room_id>')
def get_history(room_id):
    if 'user_id' not in session:
        return jsonify([]), 401
        
    conn = sqlite3.connect('messenger.db')
    c = conn.cursor()
    try:
        # Проверяем, имеет ли пользователь доступ к чату
        if room_id in [user[0] for user in get_users()]:  # Личный чат
            c.execute('''
                SELECT m.message, m.timestamp, u.username 
                FROM messages m 
                JOIN users u ON m.sender_id = u.id 
                WHERE (m.room_id = ? AND m.sender_id IN (?, ?))
                    OR (m.room_id = ? AND m.sender_id IN (?, ?))
                ORDER BY m.timestamp DESC
            ''', (room_id, session['user_id'], room_id, session['user_id'], session['user_id'], room_id))
        else:  # Групповой чат
            c.execute('''
                SELECT m.message, m.timestamp, u.username 
                FROM messages m 
                JOIN users u ON m.sender_id = u.id 
                JOIN room_users ru ON m.room_id = ru.room_id 
                WHERE m.room_id = ? AND ru.user_id = ?
                ORDER BY m.timestamp DESC
            ''', (room_id, session['user_id']))
        
        messages = c.fetchall()
        return jsonify(messages)
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return jsonify([]), 500
    finally:
        conn.close()

# Вспомогательная функция для получения списка пользователей
def get_users():
    conn = sqlite3.connect('messenger.db')
    c = conn.cursor()
    try:
        c.execute('SELECT id, username FROM users WHERE id != ?', (session['user_id'],))
        return c.fetchall()
    finally:
        conn.close()

@app.route('/create_group', methods=['POST'])
def create_group():
    name = request.form['group_name']
    conn = sqlite3.connect('messenger.db')
    c = conn.cursor()
    c.execute('INSERT INTO rooms (name, is_group, creator_id) VALUES (?, 1, ?)', 
             (name, session['user_id']))
    room_id = c.lastrowid
    c.execute('INSERT INTO room_users (room_id, user_id) VALUES (?, ?)', 
             (room_id, session['user_id']))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

# SocketIO события
@socketio.on('connect')
def handle_connect():
    if 'user_id' in session:
        conn = sqlite3.connect('messenger.db')
        c = conn.cursor()
        c.execute('UPDATE users SET online = 1 WHERE id = ?', (session['user_id'],))
        conn.commit()
        conn.close()
        emit('user_status', {'user_id': session['user_id'], 'online': True}, broadcast=True)

@socketio.on('disconnect')
def handle_disconnect():
    if 'user_id' in session:
        conn = sqlite3.connect('messenger.db')
        c = conn.cursor()
        c.execute('UPDATE users SET online = 0 WHERE id = ?', (session['user_id'],))
        conn.commit()
        conn.close()
        emit('user_status', {'user_id': session['user_id'], 'online': False}, broadcast=True)

@socketio.on('send_message')
def handle_message(data):
    if 'user_id' not in session:
        return
        
    room_id = data['room_id']
    message = data['message']
    is_group = data.get('is_group', False)
    
    conn = sqlite3.connect('messenger.db')
    c = conn.cursor()
    try:
        # Сохраняем сообщение
        c.execute('''INSERT INTO messages 
                    (sender_id, room_id, message, timestamp, is_group) 
                    VALUES (?, ?, ?, ?, ?)''',
                 (session['user_id'], room_id, message, 
                  datetime.now().strftime('%Y-%m-%d %H:%M:%S'), is_group))
        
        # Получаем имя отправителя
        c.execute('SELECT username FROM users WHERE id = ?', (session['user_id'],))
        username = c.fetchone()[0]
        
        conn.commit()
        
        # Формируем данные сообщения
        msg_data = {
            'sender_id': session['user_id'],
            'username': username,
            'message': message,
            'timestamp': datetime.now().strftime('%H:%M'),
            'room_id': room_id
        }
        
        # Отправляем сообщение всем в комнате
        emit('new_message', msg_data, room=str(room_id))
        
    except sqlite3.Error as e:
        print(f"Database error: {e}")
    finally:
        conn.close()

@app.route('/add_to_group', methods=['POST'])
def add_to_group():
    if 'user_id' not in session:
        return jsonify({
            'status': 'error',
            'message': 'Необходима авторизация',
            'type': 'error'
        }), 401
    
    group_id = request.form['group_id']
    user_id = request.form['user_id']
    
    conn = sqlite3.connect('messenger.db')
    c = conn.cursor()
    
    c.execute('SELECT * FROM room_users WHERE room_id = ? AND user_id = ?', (group_id, user_id))
    if c.fetchone():
        conn.close()
        return jsonify({
            'status': 'error',
            'message': 'Пользователь уже в группе',
            'type': 'warning'
        }), 400
    
    c.execute('INSERT INTO room_users (room_id, user_id) VALUES (?, ?)', (group_id, user_id))
    c.execute('SELECT name FROM rooms WHERE id = ?', (group_id,))
    group_name = c.fetchone()[0]
    conn.commit()
    conn.close()
    
    socketio.emit('group_added', {
        'group_id': group_id,
        'group_name': group_name
    }, room=str(user_id))
    
    return jsonify({
        'status': 'success',
        'message': 'Пользователь успешно добавлен в группу',
        'type': 'success'
    })

@app.route('/delete_group', methods=['POST'])
def delete_group():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    group_id = request.form['group_id']
    
    conn = sqlite3.connect('messenger.db')
    c = conn.cursor()
    # Проверяем, что текущий пользователь — создатель группы
    c.execute('SELECT creator_id FROM rooms WHERE id = ? AND is_group = 1', (group_id,))
    creator = c.fetchone()
    if not creator or creator[0] != session['user_id']:
        conn.close()
        return 'Только создатель может удалить группу'
    
    # Удаляем группу и связанные данные
    c.execute('DELETE FROM rooms WHERE id = ?', (group_id,))
    c.execute('DELETE FROM room_users WHERE room_id = ?', (group_id,))
    c.execute('DELETE FROM messages WHERE room_id = ?', (group_id,))
    conn.commit()
    conn.close()
    
    # Уведомляем всех участников об удалении группы
    socketio.emit('group_deleted', {'group_id': group_id}, room=str(group_id))
    
    return redirect(url_for('index'))

@app.route('/leave_group', methods=['POST'])
def leave_group():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    group_id = request.form['group_id']
    
    conn = sqlite3.connect('messenger.db')
    c = conn.cursor()
    # Проверяем, что пользователь в группе
    c.execute('SELECT * FROM room_users WHERE room_id = ? AND user_id = ?', 
             (group_id, session['user_id']))
    if not c.fetchone():
        conn.close()
        return 'Вы не в этой группе'
    
    # Нельзя выйти создателю, если он последний
    c.execute('SELECT creator_id FROM rooms WHERE id = ?', (group_id,))
    creator_id = c.fetchone()[0]
    if creator_id == session['user_id']:
        c.execute('SELECT COUNT(*) FROM room_users WHERE room_id = ?', (group_id,))
        if c.fetchone()[0] == 1:
            conn.close()
            return 'Создатель не может выйти, пока группа не пуста. Удалите группу.'
    
    # Удаляем пользователя из группы
    c.execute('DELETE FROM room_users WHERE room_id = ? AND user_id = ?', 
             (group_id, session['user_id']))
    conn.commit()
    conn.close()
    
    # Уведомляем пользователя о выходе
    socketio.emit('group_left', {'group_id': group_id}, room=str(session['user_id']))
    
    return redirect(url_for('index'))

@socketio.on('typing')
def handle_typing(data):
    room_id = data['room_id']
    is_group = data.get('is_group', False)
    
    if is_group:
        # Для групповых чатов отправляем в комнату группы
        emit('user_typing', {
            'user_id': session['user_id'],
            'username': session['username'],
            'room_id': room_id
        }, room=str(room_id))
    else:
        # Для личных чатов отправляем и в комнату отправителя, и в комнату получателя
        emit('user_typing', {
            'user_id': session['user_id'],
            'username': session['username'],
            'room_id': room_id
        }, room=str(room_id))  # Отправляем получателю
        
        emit('user_typing', {
            'user_id': session['user_id'],
            'username': session['username'],
            'room_id': session['user_id']
        }, room=str(session['user_id']))  # Отправляем отправителю

@socketio.on('join')
def on_join(data):
    room = str(data['room'])
    join_room(room)

@app.route('/get_last_message/<int:room_id>')
def get_last_message(room_id):
    conn = sqlite3.connect('messenger.db')
    c = conn.cursor()
    c.execute('''
        SELECT m.message, m.timestamp, u.username 
        FROM messages m 
        JOIN users u ON m.sender_id = u.id 
        WHERE m.room_id = ? 
        ORDER BY m.timestamp DESC 
        LIMIT 1
    ''', (room_id,))
    message = c.fetchone()
    conn.close()
    return jsonify(message if message else None)

if __name__ == '__main__':
    socketio.run(app, port=5000, debug=True)