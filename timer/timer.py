import tkinter as tk
from tkinter import messagebox
import time
import winsound

def countdown(count):
    global timer_label
    if count > 0:
        mins, secs = divmod(count, 60)
        timer_label.config(text=f"{mins:02d}:{secs:02d}")
        root.after(1000, countdown, count-1)
    else:
        timer_label.config(text="Время вышло!")
        winsound.Beep(2500, 1000)  # Проигрывает звук
        response = messagebox.askyesno("Таймер", "Повторить таймер?")
        if response:
            repeat_timer()
        else:
            change_timer()

def repeat_timer():
    global timer_label
    timer_label.config(text="00:00")
    countdown(minutes * 60)

def change_timer():
    global minutes
    minutes = int(input("Введите новую длительность таймера в минутах: "))
    countdown(minutes * 60)

def start_timer():
    global timer_label
    timer_label = tk.Label(root, text="00:00", font=("Helvetica", 48))
    timer_label.pack()
    countdown(minutes * 60)

minutes = int(input("Введите длительность таймера в минутах: "))

root = tk.Tk()
root.attributes("-topmost", True)  # Окно поверх всех окон
root.geometry("200x100")  # Размер окна

start_button = tk.Button(root, text="Старт", command=start_timer)
start_button.pack()

root.mainloop()
