import pytchat
import socks
import socket
import requests
from urllib3.contrib.socks import SOCKSProxyManager
from chat_app import ChatApp
import time
from datetime import datetime

class YouTubeChatBot:
    def __init__(self, proxy_host: str = '127.0.0.1', proxy_port: int = 1080):
        # Настраиваем SOCKS5 прокси
        socks.set_default_proxy(socks.SOCKS5, proxy_host, proxy_port)
        socket.socket = socks.socksocket
        
        # Создаем менеджер прокси для requests
        self.proxy_manager = SOCKSProxyManager(
            f'socks5://{proxy_host}:{proxy_port}/'
        )
        
        # Настраиваем сессию requests с прокси
        self.session = requests.Session()
        self.session.proxies = {
            'http': f'socks5://{proxy_host}:{proxy_port}',
            'https': f'socks5://{proxy_host}:{proxy_port}'
        }
        
        # Инициализируем чат с нейросетью
        self.chat_app = ChatApp()
        self.chat_app.set_model("CohereForAI/c4ai-command-r-plus-08-2024")
        
        # Настройки для анализа сообщений
        self.stream_topic = None
        self.last_message_time = 0
        self.message_cooldown = 5  # секунды между ответами
        self.message_count = 0
        self.topic_update_interval = 10  # количество сообщений между обновлениями тематики

    def print_separator(self, text: str = None):
        """Печать разделителя с текстом"""
        width = 80
        if text:
            text = f" {text} "
            print("\n" + "=" * width)
            print(text.center(width, "="))
            print("=" * width + "\n")
        else:
            print("\n" + "-" * width + "\n")

    def analyze_stream_topic(self, messages: list) -> str:
        """Анализ тематики стрима по сообщениям"""
        if not messages:
            return "общий"
            
        messages_text = "\n".join([msg.message for msg in messages])
        prompt = f"""Ты - зритель на стриме. Проанализируй следующие сообщения из чата и определи, о чем сейчас идет разговор:
        {messages_text}
        
        Ответь одним словом или короткой фразой, описывающей текущую тему обсуждения.
        Если тема изменилась, укажи новую тему.
        Используй простые и понятные слова."""
        
        response, _ = self.chat_app.send_message(prompt)
        return response.lower().strip()

    def is_interesting_message(self, message: str) -> bool:
        """Проверка, стоит ли отвечать на сообщение"""
        # Пропускаем короткие или неинформативные сообщения
        if len(message) < 5:
            return False
            
        # Пропускаем сообщения, содержащие только эмодзи или специальные символы
        if all(not c.isalnum() for c in message):
            return False
            
        # Проверяем кд на ответы
        current_time = time.time()
        if current_time - self.last_message_time < self.message_cooldown:
            return False
            
        return True

    def generate_response(self, message: str) -> tuple:
        """Сгенерировать ответ на словацком и русском языках от лица зрителя"""
        prompt = f"""Ты - зритель на стриме. Тематика стрима: {self.stream_topic}.
        Напиши короткий ответ на словацком языке на сообщение: "{message}".
        
        Важные правила:
        1. Отвечай как обычный зритель, а не как автор канала
        2. Не используй формальные обращения
        3. Будь дружелюбным и неформальным
        4. Используй разговорный стиль
        5. Не пиши слишком длинные ответы
        6. Не используй сложные конструкции
        7. Отвечай так, как будто ты общаешься с другими зрителями
        
        Формат ответа:
        Словацкий: [твой ответ на словацком языке]
        Русский: [перевод ответа на русский язык]"""
        
        response, _ = self.chat_app.send_message(prompt)
        
        # Разделяем ответ на словацкий и русский варианты
        parts = response.split('\n')
        slovak_response = parts[0].replace('Словацкий:', '').strip()
        russian_translation = parts[1].replace('Русский:', '').strip() if len(parts) > 1 else ""
        
        # Если русский перевод отсутствует, генерируем его отдельно
        if not russian_translation:
            translation_prompt = f"""Переведи на русский язык следующую фразу, сохраняя разговорный стиль: "{slovak_response}"
            Ответ должен быть коротким и неформальным."""
            russian_translation, _ = self.chat_app.send_message(translation_prompt)
            russian_translation = russian_translation.strip()
        
        return slovak_response, russian_translation

    def process_chat(self, video_id: str):
        """Обработка чата и генерация ответов"""
        print("Начинаю отслеживание чата через SOCKS5 прокси...")
        print("Анализирую тематику стрима...")
        
        try:
            chat = pytchat.create(video_id=video_id)
            recent_messages = []
            
            # Собираем первые сообщения для анализа тематики
            for _ in range(10):
                if chat.is_alive():
                    items = chat.get().sync_items()
                    if items:
                        recent_messages.extend(items)
                        time.sleep(1)
            
            self.stream_topic = self.analyze_stream_topic(recent_messages)
            self.print_separator(f"ТЕМАТИКА СТРИМА: {self.stream_topic.upper()}")
            print("Ожидаю интересные сообщения...")
            
            while chat.is_alive():
                for c in chat.get().sync_items():
                    self.message_count += 1
                    recent_messages.append(c)
                    
                    # Обновляем тематику каждые N сообщений
                    if self.message_count % self.topic_update_interval == 0:
                        new_topic = self.analyze_stream_topic(recent_messages[-self.topic_update_interval:])
                        if new_topic != self.stream_topic:
                            self.stream_topic = new_topic
                            self.print_separator(f"НОВАЯ ТЕМАТИКА: {self.stream_topic.upper()}")
                    
                    if self.is_interesting_message(c.message):
                        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Новое сообщение от {c.author.name}:")
                        print(f"Текст: {c.message}")
                        
                        # Генерируем ответ
                        slovak_response, russian_translation = self.generate_response(c.message)
                        
                        print("\nПредлагаемый ответ:")
                        print(f"Словацкий: {slovak_response}")
                        print(f"Русский: {russian_translation}")
                        self.print_separator()
                        
                        self.last_message_time = time.time()
                    
                    # Поддерживаем размер буфера сообщений
                    if len(recent_messages) > 100:
                        recent_messages = recent_messages[-100:]
                    
        except Exception as e:
            print(f"Произошла ошибка: {str(e)}")
        