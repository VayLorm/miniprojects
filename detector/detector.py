import psutil
import time
from tkinter import Tk, messagebox

miner_keywords = ['miner', 'cryptominer', 'mining']

def show_alert():
    # Создаем скрытое главное окно
    root = Tk()
    root.withdraw()  # Скрываем главное окно

    # Устанавливаем окно поверх всех окон
    root.attributes("-topmost", True)

    # Показываем сообщение
    messagebox.showinfo("Внимание!", "Обнаружен майнер!")

    # Уничтожаем главное окно после показа сообщения
    root.destroy()

def check_for_miners():
    for proc in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
        try:
            process_name = proc.info['name']
            process_cmdline = proc.info['cmdline'] if proc.info['cmdline'] else []

            # Логирование текущего процесса
            print(f"Проверка процесса: {process_name}, PID: {proc.info['pid']}, Командная строка: {' '.join(process_cmdline)}")

            if any(keyword in process_name.lower() for keyword in miner_keywords) or \
               any(keyword in ' '.join(process_cmdline).lower() for keyword in miner_keywords):
                  show_alert()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

while True:
    check_for_miners()
    time.sleep(60)
