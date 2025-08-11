from flask import Flask, render_template, request
from flask_socketio import SocketIO

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins="*")

@socketio.on('connect')
def handle_connect():
    print(f'Client connected: {request.sid}')

@socketio.on('message')
def handle_message(data):
    print(f'received message: {data}')
    socketio.emit('response', {'data': 'Server received: ' + str(data['data'])})

if __name__ == '__main__':
    socketio.run(app)