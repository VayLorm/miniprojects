from youtube_chat import YouTubeChatBot
import sys
import pyperclip
import re

def get_video_id_from_clipboard() -> str:
    """Получить ID видео из буфера обмена"""
    clipboard_text = pyperclip.paste()
    
    # Паттерны для извлечения ID видео из различных форматов URL
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})',  # Обычный URL
        r'^([a-zA-Z0-9_-]{11})$'  # Только ID
    ]
    
    for pattern in patterns:
        match = re.search(pattern, clipboard_text)
        if match:
            return match.group(1)
    
    return None

def main():
    print("YouTube Chat Bot - Генератор ответов на словацком языке")
    print("=" * 50)
    
    # Проверяем буфер обмена
    video_id = get_video_id_from_clipboard()
    if video_id:
        print(f"\nНайден ID видео в буфере обмена: {video_id}")
        use_clipboard = input("Использовать этот ID? (y/n): ").lower().strip()
        if use_clipboard == 'y':
            print(f"Используется ID: {video_id}")
        else:
            video_id = None
    
    # Если ID не найден в буфере или пользователь отказался его использовать
    if not video_id:
        video_id = input("\nВведите ID трансляции YouTube: ").strip()
    
    try:
        # Создаем и запускаем бота с настройками прокси
        bot = YouTubeChatBot(
            proxy_host='127.0.0.1',
            proxy_port=1080
        )
        bot.process_chat(video_id)
    except KeyboardInterrupt:
        print("\nБот остановлен пользователем")
    except Exception as e:
        print(f"\nПроизошла ошибка: {str(e)}")

if __name__ == "__main__":
    main() 