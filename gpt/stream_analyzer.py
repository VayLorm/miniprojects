import pytube
import vosk
import json
import pyaudio
from chat_app import ChatApp
import time
from datetime import datetime
import wave
import os
import socks
import socket
import requests
from urllib3.contrib.socks import SOCKSProxyManager

class StreamAnalyzer:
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
        
        # Инициализация модели VOSK
        model_path = "vosk-model-small-ru-0.22"  # Путь к модели русского языка
        if not os.path.exists(model_path):
            print("Скачиваем модель VOSK...")
            import urllib.request
            url = "https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip"
            urllib.request.urlretrieve(url, "model.zip")
            import zipfile
            with zipfile.ZipFile("model.zip", 'r') as zip_ref:
                zip_ref.extractall(".")
            os.remove("model.zip")
            
        self.model = vosk.Model(model_path)
        self.recognizer = vosk.KaldiRecognizer(self.model, 16000)
        
        # Инициализация чата с нейросетью
        self.chat_app = ChatApp()
        self.chat_app.set_model("CohereForAI/c4ai-command-r-plus-08-2024")
        
        # Буфер для хранения контекста
        self.streamer_context = []
        self.last_processed_time = 0
        self.audio_buffer = []
        
    def get_audio_stream(self, video_id: str):
        """Получение аудио потока со стрима"""
        try:
            # Используем прокси для получения потока
            stream = pytube.YouTube(
                f"https://youtu.be/{video_id}",
                proxies=self.session.proxies
            )
            audio = stream.streams.filter(only_audio=True).first()
            return audio.url
        except Exception as e:
            print(f"Ошибка при получении аудио потока: {str(e)}")
            return None
            
    def process_audio_chunk(self, audio_chunk):
        """Обработка фрагмента аудио и распознавание речи"""
        try:
            if self.recognizer.AcceptWaveform(audio_chunk):
                result = json.loads(self.recognizer.Result())
                return result.get("text", "")
            return ""
        except Exception as e:
            print(f"Ошибка при обработке аудио: {str(e)}")
            return ""
            
    def analyze_streamer_speech(self, text: str) -> dict:
        """Анализ речи стримера и генерация ответа"""
        if not text.strip():
            return {"context": "", "response": ""}
            
        # Анализ контекста
        context_prompt = f"""Стример сказал: "{text}"
        Проанализируй контекст и определи:
        1. О чем говорит стример
        2. Какие эмоции передает
        3. Какой тон общения использует
        
        Ответь коротко и по существу."""
        
        context, _ = self.chat_app.send_message(context_prompt)
        
        # Генерация ответа на словацком
        response_prompt = f"""Ты - зритель на стриме. Стример сказал: "{text}"
        Напиши короткий ответ на словацком языке.
        
        Важные правила:
        1. Отвечай как обычный зритель
        2. Будь дружелюбным и неформальным
        3. Используй разговорный стиль
        4. Не пиши слишком длинные ответы
        5. Отвечай так, как будто ты общаешься со стримером
        
        Ответ должен быть на словацком языке."""
        
        response, _ = self.chat_app.send_message(response_prompt)
        
        return {
            "context": context,
            "response": response.strip()
        }
        
    def process_stream(self, video_id: str):
        """Основной метод обработки стрима"""
        print("Начинаю анализ речи стримера...")
        
        try:
            audio_url = self.get_audio_stream(video_id)
            if not audio_url:
                print("Не удалось получить аудио поток")
                return
                
            # Настройка аудио потока
            p = pyaudio.PyAudio()
            stream = p.open(format=pyaudio.paInt16,
                          channels=1,
                          rate=16000,
                          input=True,
                          frames_per_buffer=8000)
            
            print("Начинаю запись и анализ речи...")
            
            while True:
                # Чтение аудио данных
                data = stream.read(8000)
                if len(data) == 0:
                    break
                    
                # Обработка аудио
                text = self.process_audio_chunk(data)
                
                if text:
                    # Анализ и генерация ответа
                    result = self.analyze_streamer_speech(text)
                    
                    # Вывод результатов
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    print(f"\n[{timestamp}] Стример: {text}")
                    print(f"Контекст: {result['context']}")
                    print(f"Предлагаемый ответ: {result['response']}")
                    
                    # Обновление контекста
                    self.streamer_context.append(result)
                    if len(self.streamer_context) > 10:
                        self.streamer_context = self.streamer_context[-10:]
                        
                time.sleep(0.1)  # Задержка для предотвращения перегрузки
                
        except KeyboardInterrupt:
            print("\nАнализ остановлен пользователем")
        except Exception as e:
            print(f"Произошла ошибка: {str(e)}")
        finally:
            # Закрытие аудио потока
            stream.stop_stream()
            stream.close()
            p.terminate() 