import socketio
import requests

# Конфигурация
SERVER = "http://localhost:5000"
LOGIN = "1"
PASSWORD = "5UQ-XnR-HnD-87Y"

# 1. Авторизация через HTTP
session = requests.Session()
session.post(f"{SERVER}/login", data={"username": LOGIN, "password": PASSWORD})

# 2. Подключение к Socket.IO с куками авторизации
sio = socketio.Client()

@sio.event
def connect():
    print("Успешное подключение! Сервер обновил онлайн-статус")

@sio.event
def user_status(data):
    print("Статус:", data)

sio.connect(
    SERVER,
    headers={"Cookie": "; ".join([f"{k}={v}" for k, v in session.cookies.get_dict().items()])}
)

# 3. Поддерживаем соединение
try:
    while True: 
        pass
except KeyboardInterrupt:
    sio.disconnect()