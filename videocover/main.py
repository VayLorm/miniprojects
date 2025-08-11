# ===Created by VayLorm===
# .-----------------------------------------------------.
# |     █████╗     ██╗   ██╗██╗██████╗ ██╗   ██╗███████╗|
# |    ██╔══██╗    ██║   ██║██║██╔══██╗██║   ██║██╔════╝|
# |    ███████║    ██║   ██║██║██████╔╝██║   ██║███████╗|
# |    ██╔══██║    ╚██╗ ██╔╝██║██╔══██╗██║   ██║╚════██║|
# |    ██║  ██║     ╚████╔╝ ██║██║  ██║╚██████╔╝███████║|
# |    ╚═╝  ╚═╝      ╚═══╝  ╚═╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝|
# |                                                     |
# |    ██████╗  █████╗ ██████╗ ████████╗                |
# |    ██╔══██╗██╔══██╗██╔══██╗╚══██╔══╝                |
# |    ██████╔╝███████║██████╔╝   ██║                   |
# |    ██╔═══╝ ██╔══██║██╔══██╗   ██║                   |
# |    ██║     ██║  ██║██║  ██║   ██║                   |
# |    ╚═╝     ╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝                   |
# '-----------------------------------------------------'
# ===For Nedohakers===


# +===================+
# |IMPORTING LIBRARIES|
# +===================+
import cv2
import tkinter as tk
from PIL import Image, ImageTk

# +=========+
# |Main Part|
# +=========+
class VideoWindow(tk.Toplevel):
    def __init__(self, video_path):
        super().__init__()
        self.geometry("800x600")
        self.overrideredirect(True)
        self.protocol('WM_DELETE_WINDOW', self.doSomething)
        root.attributes('-disabled', True)
        self.center()
        self.resizable(False, False)

        # Открываем видео
        self.video = cv2.VideoCapture(video_path)
        if not self.video.isOpened():
            print("Ошибка: не удалось открыть видео.")
            self.destroy()
            return

        # Создаем метку для отображения видео
        self.label = tk.Label(self)
        self.label.pack(fill=tk.BOTH, expand=True)  # Заполняем всё доступное пространство

        self.update_frame()

    def doSomething(self):
        print("...")

    def center(self):
        # Получаем ширину и высоту экрана
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()

        # Вычисляем координаты центра экрана
        center_x = int(screen_width / 2 - 400)  # 400 - половина ширины окна
        center_y = int(screen_height / 2 - 300)  # 300 - половина высоты окна

        # Устанавливаем координаты окна
        self.geometry(f"800x600+{center_x}+{center_y}")

    def update_frame(self):
        # Читаем кадр из видео
        ret, frame = self.video.read()
        if ret:
            # Преобразуем BGR в RGB
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # Изменяем размер кадра, чтобы он соответствовал размеру окна
            frame = cv2.resize(frame, (800, 600))

            # Преобразуем в изображение PIL
            img = Image.fromarray(frame)
            # Преобразуем в изображение Tkinter
            img = ImageTk.PhotoImage(img)
            self.label.config(image=img)
            self.label.image = img

            # Запланируем следующий кадр
            self.after(30, self.update_frame)
        else:
            self.close()

    def close(self):
        self.video.release()
        self.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()

    video_window = VideoWindow("video.mp4")
    video_window.mainloop()
