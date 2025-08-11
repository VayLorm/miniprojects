import pyautogui
import time
import webbrowser
import pyperclip

def link_open(link):
    webbrowser.open(link, new=0, autoraise=True)

def write_on_chat(message):
    pyperclip.copy(message)

    # Ждем загрузки страницы
    time.sleep(8)  # Увеличьте время ожидания, если интернет медленный

    # Загружаем изображение поля ввода чата
    chat_input_image = 'chat_input.png'  # Путь к вашему изображению

    # Находим поле ввода чата на экране
    location = pyautogui.locateOnScreen(chat_input_image, confidence=0.8)

    if location:
        # Получаем координаты центра поля ввода
        x, y = pyautogui.center(location)
    
        # Перемещаем курсор к полю ввода чата
        pyautogui.moveTo(x, y)
        time.sleep(1)  # Небольшая пауза перед вводом
    
        # Клик
        pyautogui.click()
        time.sleep(1)
    
        pyautogui.keyDown('ctrl')
        pyautogui.press('v')
        pyautogui.keyUp('ctrl')
    
        # Отправляем сообщение (нажимаем Enter)
        pyautogui.press('enter')
    
        print("Сообщение отправлено!")
    else:
        print("Поле ввода чата не найдено.")

link = input("a: ")
message = input("b: ")
write_on_chat(message)