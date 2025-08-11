from flask import Flask, render_template, request, session, redirect, url_for, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
from werkzeug.security import generate_password_hash, check_password_hash
from db import db
from models import User, Message, Chat
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///messenger.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
socketio = SocketIO(app)
online_users = set()

# Создание таблиц
with app.app_context():
    db.create_all()

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    chats = Chat.query.filter((Chat.user1_id == user.id) | (Chat.user2_id == user.id)).all()
    contacts = [chat.user1 if chat.user2_id == user.id else chat.user2 for chat in chats]
    return render_template('index.html', user=user, contacts=contacts)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if User.query.filter_by(username=username).first():
            return render_template('register.html', error='Username already exists')
        user = User(username=username, password=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            return redirect(url_for('index'))
        return render_template('login.html', error='Invalid credentials')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('login'))

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    if request.method == 'POST':
        new_username = request.form['username']
        if new_username and new_username != user.username:
            user.username = new_username
            db.session.commit()
        return redirect(url_for('index'))
    return render_template('index.html', user=user, show_settings=True)

@app.route('/create_chat', methods=['POST'])
def create_chat():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    username = request.form['username']
    user = User.query.get(session['user_id'])
    target_user = User.query.filter_by(username=username).first()
    if not target_user:
        return jsonify({'error': 'User not found'}), 404
    if target_user.id == user.id:
        return jsonify({'error': 'Cannot chat with yourself'}), 400
    
    chat = Chat.query.filter(
        ((Chat.user1_id == user.id) & (Chat.user2_id == target_user.id)) |
        ((Chat.user1_id == target_user.id) & (Chat.user2_id == user.id))
    ).first()
    if not chat:
        chat = Chat(user1_id=user.id, user2_id=target_user.id)
        db.session.add(chat)
        db.session.commit()
    
    socketio.emit('new_chat', {
        'user_id': target_user.id,
        'username': target_user.username
    }, room=str(user.id))
    socketio.emit('new_chat', {
        'user_id': user.id,
        'username': user.username
    }, room=str(target_user.id))
    
    return jsonify({'success': True, 'user_id': target_user.id, 'username': target_user.username})

@app.route('/get_messages/<int:contact_id>')
def get_messages(contact_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    user_id = session['user_id']
    messages = Message.query.filter(
        ((Message.sender_id == user_id) & (Message.receiver_id == contact_id)) |
        ((Message.sender_id == contact_id) & (Message.receiver_id == user_id))
    ).order_by(Message.timestamp.asc()).all()
    return jsonify([{
        'sender_id': msg.sender_id,
        'content': msg.content,
        'timestamp': msg.timestamp.strftime('%Y-%m-%d %H:%M:%S')
    } for msg in messages])

@socketio.on('connect')
def handle_connect():
    if 'user_id' in session:
        user_id = session['user_id']
        online_users.add(user_id)
        join_room(str(user_id))
        # Отправляем текущий список онлайн-пользователей новому клиенту
        emit('online_users', {'users': list(online_users)}, room=str(user_id))
        # Уведомляем всех о новом подключении
        emit('user_status', {'user_id': user_id, 'online': True}, broadcast=True)

@socketio.on('disconnect')
def handle_disconnect():
    if 'user_id' in session:
        user_id = session['user_id']
        online_users.remove(user_id)
        emit('user_status', {'user_id': user_id, 'online': False}, broadcast=True)

@socketio.on('join')
def on_join(data):
    room = data['room']
    join_room(room)

@socketio.on('message')
def handle_message(data):
    sender_id = session['user_id']
    receiver_id = int(data['receiver_id'])
    content = data['content']
    room = f"{min(sender_id, receiver_id)}_{max(sender_id, receiver_id)}"
    
    message = Message(sender_id=sender_id, receiver_id=receiver_id, content=content)
    db.session.add(message)
    db.session.commit()
    
    emit('message', {
        'sender_id': sender_id,
        'content': content,
        'timestamp': message.timestamp.strftime('%Y-%m-%d %H:%M:%S')
    }, room=room)

if __name__ == '__main__':
    socketio.run(app, port=8080, debug=True)