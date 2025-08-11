import json
import os
import requests
import pyperclip
import tkinter as tk
from tkinter import simpledialog, messagebox

# Имя файла для хранения вебхука
WEBHOOK_FILE = 'webhook.json'

def load_webhook():
    """Загружает вебхук из файла, если он существует."""
    if os.path.exists(WEBHOOK_FILE):
        with open(WEBHOOK_FILE, 'r') as file:
            data = json.load(file)
            return data.get('webhook')
    return None

def save_webhook(webhook):
    """Сохраняет вебхук в файл."""
    with open(WEBHOOK_FILE, 'w') as file:
        json.dump({'webhook': webhook}, file)

def prompt_for_webhook():
    """Запрашивает у пользователя вебхук."""
    def submit_webhook():
        webhook = webhook_entry.get()
        if webhook:
            save_webhook(webhook)
            dialog.destroy()
        else:
            messagebox.showerror("Ошибка", "Вебхук не может быть пустым.")

    dialog = tk.Toplevel()
    dialog.title("Введите вебхук")

    tk.Label(dialog, text="Пожалуйста, введите ваш вебхук:").pack(pady=5)
    
    webhook_entry = tk.Entry(dialog, width=50)
    webhook_entry.pack(pady=5)

    submit_button = tk.Button(dialog, text="OK", command=submit_webhook)
    submit_button.pack(side=tk.LEFT, padx=5, pady=5)

    cancel_button = tk.Button(dialog, text="Отмена", command=lambda: dialog.destroy())
    cancel_button.pack(side=tk.RIGHT, padx=5, pady=5)

    dialog.transient(root)  # Устанавливаем диалог как дочерний к главному окну
    dialog.grab_set()  # Блокируем взаимодействие с главным окном до закрытия диалога
    root.wait_window(dialog)  # Ждем закрытия диалога

def reset_webhook():
    """Сбрасывает (удаляет) вебхук."""
    if os.path.exists(WEBHOOK_FILE):
        os.remove(WEBHOOK_FILE)
        messagebox.showinfo("Сброс", "Вебхук успешно сброшен.")
    else:
        messagebox.showinfo("Сброс", "Вебхук не найден.")

def send_embed(title, description, image_url=None, thumbnail_url=None):
    """Отправляет embed-сообщение на указанный вебхук."""
    webhook = load_webhook()
    
    if not webhook:
        prompt_for_webhook()
        webhook = load_webhook()  # Загружаем снова после ввода
    
    if not webhook:
        messagebox.showerror("Ошибка", "Вебхук не задан. Операция отменена.")
        return  # Прекращаем выполнение функции

    hex_color = "#007aff"
    decimal_color = int(hex_color.lstrip('#'), 16)

    embed = {
        "title": title,
        "description": description,
        "color": decimal_color,
        "footer": {
            "text": "С уважением, администрация MineReam",
            "icon_url": "https://images-ext-1.discordapp.net/external/6gJ7j-W2ofqtj4kJ5peVmhYNpgu5oF_hbVG4CDDC870/https/cdn.discordapp.com/icons/1275810001289609236/9d59619b3e443358ae95a698aabc6f6c.png?format=webp&quality=lossless"
        }
    }

    if image_url:
        embed["image"] = {"url": image_url}
    
    if thumbnail_url:
        embed["thumbnail"] = {"url": thumbnail_url}

    data = {'embeds': [embed]}
    
    try:
        response = requests.post(webhook, data=json.dumps(data), headers={'Content-Type': 'application/json'})
        
        if response.status_code == 204:
            messagebox.showinfo("Успех", "Embed-сообщение успешно отправлено!")
        else:
            messagebox.showerror("Ошибка", f"Ошибка при отправке сообщения: {response.status_code}, {response.text}")
    
    except requests.exceptions.RequestException as e:
        messagebox.showerror("Ошибка", f"Произошла ошибка при отправке запроса: {e}")
    pyperclip.copy(data)

def toggle_image_entry():
    """Включает или отключает поле ввода для URL изображения в зависимости от состояния чекбокса."""
    if add_image_var.get():
        image_entry.config(state=tk.NORMAL)  # Разрешаем ввод
    else:
        image_entry.config(state=tk.DISABLED)  # Запрещаем ввод
        image_entry.delete(0, tk.END)  # Очищаем поле

def toggle_thumbnail_entry():
    """Включает или отключает поле ввода для URL миниатюры в зависимости от состояния чекбокса."""
    if add_thumbnail_var.get():
        thumbnail_entry.config(state=tk.NORMAL)  # Разрешаем ввод
    else:
        thumbnail_entry.config(state=tk.DISABLED)  # Запрещаем ввод
        thumbnail_entry.delete(0, tk.END)  # Очищаем поле

def submit():
    title = title_entry.get()
    description = description_entry.get("1.0", tk.END).strip()
    
    image_url = image_entry.get() if add_image_var.get() else None
    thumbnail_url = thumbnail_entry.get() if add_thumbnail_var.get() else None
    
    send_embed(title, description, image_url, thumbnail_url)

# Создаем главное окно
root = tk.Tk()
root.title("Embed Generator")

# Заголовок
tk.Label(root, text="Заголовок:").pack(pady=5)
title_entry = tk.Entry(root, width=50)
title_entry.pack(pady=5)

# Описание
tk.Label(root, text="Описание:").pack(pady=5)
description_entry = tk.Text(root, height=10, width=50)
description_entry.pack(pady=5)

# Чекбоксы для изображения и миниатюры
add_image_var = tk.BooleanVar()
add_thumbnail_var = tk.BooleanVar()

tk.Checkbutton(root, text="Добавить изображение", variable=add_image_var, command=toggle_image_entry).pack(pady=5)
image_entry = tk.Entry(root, width=50)
image_entry.pack(pady=5)
image_entry.config(state=tk.DISABLED)  # Изначально отключено

tk.Checkbutton(root, text="Добавить миниатюру", variable=add_thumbnail_var, command=toggle_thumbnail_entry).pack(pady=5)
thumbnail_entry = tk.Entry(root, width=50)
thumbnail_entry.pack(pady=5)
thumbnail_entry.config(state=tk.DISABLED)  # Изначально отключено

# Кнопка отправки
submit_button = tk.Button(root, text="Отправить Embed", command=submit)
submit_button.pack(pady=10)

# Кнопка сброса вебхука
reset_button = tk.Button(root, text="Сбросить вебхук", command=reset_webhook)
reset_button.pack(pady=10)

# Загружаем вебхук при старте программы
load_webhook()

# Запускаем главный цикл приложения
root.mainloop()
