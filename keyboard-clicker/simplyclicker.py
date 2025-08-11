import keyboard
import pyautogui
import time
import random
from threading import Thread


# Флаг для отслеживания состояния клика
clicking = False
stop = False

def clicker():
    global clicking
    while True:
        if clicking:
            # pyautogui.press('e')
            pyautogui.keyDown('e')
            time.sleep(0.01)
            pyautogui.keyUp('e')
            time.sleep(0.00001)
        if stop:
            exit()

# Функция для начала кликов
def start_clicking():
    global clicking
    if clicking == True:
        clicking = False
    else:
        clicking = True
    print(f"|{random.randint(1, 10)}| {clicking}\n")

# Функция для остановки кликов
def stop_clicking():
    global clicking
    clicking = False

# Установка горячих клавиш
keyboard.add_hotkey('r', start_clicking)
keyboard.add_hotkey('e+r', start_clicking)
# keyboard.add_hotkey('r', stop_clicking)

thread = Thread(target=clicker)
thread.start()

def stoping():
    global stop
    stop = True
    exit()

keyboard.add_hotkey('-', stoping)
keyboard.add_hotkey('-+e', stoping)

