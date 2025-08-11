from stream_analyzer import StreamAnalyzer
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
    print("YouTube Stream Analyzer - Анализ речи стримера")
    print("=" * 50)
    print("Этот инструмент анализирует речь стримера и генерирует ответы на словацком языке")
    print("=" * 50)
    
    # Настройки прокси
    proxy_host = input("Введите адрес SOCKS5 прокси (по умолчанию 127.0.0.1): ").strip() or '127.0.0.1'
    proxy_port = int(input("Введите порт SOCKS5 прокси (по умолчанию 1080): ").strip() or '1080')
    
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
    
    if not video_id:
        print("ID видео не указан. Завершение работы.")
        sys.exit(1)
    
    try:
        # Создаем и запускаем анализатор с настройками прокси
        analyzer = StreamAnalyzer(
            proxy_host=proxy_host,
            proxy_port=proxy_port
        )
        print("\nНастройки анализатора:")
        print(f"- SOCKS5 прокси: {proxy_host}:{proxy_port}")
        print("- Используется модель VOSK для распознавания речи")
        print("- Ответы генерируются на словацком языке")
        print("- Анализ контекста и эмоций стримера")
        print("\nДля остановки нажмите Ctrl+C")
        print("=" * 50)
        
        analyzer.process_stream(video_id)
        
    except KeyboardInterrupt:
        print("\nАнализ остановлен пользователем")
    except Exception as e:
        print(f"\nПроизошла ошибка: {str(e)}")
    finally:
        print("\nСпасибо за использование YouTube Stream Analyzer!")

if __name__ == "__main__":
    main() 