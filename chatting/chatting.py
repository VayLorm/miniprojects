import pytchat

print("Добро пожаловать!")
link_raw = input("Введите ссылку на стрим: ")
# https://www.youtube.com/watch?v=jfKfPfyJRdk
link = link_raw.split("=")[1]
print(link)
# Создаем объект чата для указанного видео
chat = pytchat.create(video_id=link)

# Храним время последнего сообщения
last_time = None

while chat.is_alive():
    for c in chat.get().sync_items():
        # Проверяем, если это сообщение новее последнего прочитанного
        if last_time is None or c.datetime > last_time:
            print(f"{c.datetime} [{c.author.name}]- {c.message}")
            last_time = c.datetime  # Обновляем время последнего сообщения