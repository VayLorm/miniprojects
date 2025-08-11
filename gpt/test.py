import pyaudio
import numpy as np
import queue
import json
from vosk import Model, KaldiRecognizer
import sys
import os
import zipfile
import requests
from tqdm import tqdm
import logging
import time
from chat_app import ChatApp
import tkinter as tk
from tkinter import scrolledtext
import threading
import asyncio
import concurrent.futures

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('recognition.log'),
        logging.StreamHandler()
    ]
)

def download_model():
    """Скачивает модель Vosk, если она отсутствует"""
    model_path = "model"
    if not os.path.exists(model_path):
        print("Модель не найдена. Начинаю загрузку...")
        url = "https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip"
        zip_path = "model.zip"
        
        # Скачивание файла с прогресс-баром
        response = requests.get(url, stream=True)
        total_size = int(response.headers.get('content-length', 0))
        
        with open(zip_path, 'wb') as f, tqdm(
            desc="Загрузка модели",
            total=total_size,
            unit='iB',
            unit_scale=True,
            unit_divisor=1024,
        ) as bar:
            for data in response.iter_content(chunk_size=1024):
                size = f.write(data)
                bar.update(size)
        
        # Распаковка архива
        print("Распаковка модели...")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(".")
        
        # Переименование папки
        os.rename("vosk-model-small-ru-0.22", model_path)
        
        # Удаление архива
        os.remove(zip_path)
        print("Модель успешно загружена и установлена!")

class AudioApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Аудио Ассистент")
        self.root.geometry("800x600")
        
        # Создаем чат-приложение
        self.chat_app = ChatApp()
        models = self.chat_app.get_available_models()
        if models:
            self.chat_app.set_model(models[0])
        
        # Создаем интерфейс
        self.create_widgets()
        
        # Очередь для аудиоданных
        self.audio_queue = queue.Queue()
        self.text_queue = queue.Queue()
        
        # Флаг для остановки потоков
        self.running = True
        
        # Контекст для нейросети
        self.context = []
        self.max_context_length = 5  # Максимальное количество сообщений в контексте
        
        # Начальный промпт для нейросети
        self.initial_prompt = """Ты - нейросеть, которая смотрит видео, но не может слышать звук. 
Тебе помогают ассистенты, которые записывают на бумаге то, что говорят в видео. 
Иногда они могут ошибаться или не успевать записывать, поэтому текст может быть неполным или содержать ошибки.
Твоя задача - понять, что происходит в видео, основываясь на этих записях, и давать краткие комментарии."""

        # Запускаем потоки
        self.start_threads()
    
    def create_widgets(self):
        # Область для логов
        self.log_frame = tk.LabelFrame(self.root, text="Логи", padx=5, pady=5)
        self.log_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(self.log_frame, height=10)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Область для комментариев нейросети
        self.ai_frame = tk.LabelFrame(self.root, text="Комментарии нейросети", padx=5, pady=5)
        self.ai_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.ai_text = scrolledtext.ScrolledText(self.ai_frame, height=10)
        self.ai_text.pack(fill=tk.BOTH, expand=True)
        
        # Кнопка остановки
        self.stop_button = tk.Button(self.root, text="Остановить", command=self.stop)
        self.stop_button.pack(pady=5)
    
    def log(self, message):
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
    
    def ai_comment(self, message):
        self.ai_text.insert(tk.END, f"{message}\n")
        self.ai_text.see(tk.END)
    
    def audio_callback(self, in_data, frame_count, time_info, status):
        if status:
            self.log(f"Статус аудио: {status}")
        
        audio_data = np.frombuffer(in_data, dtype=np.int16)
        
        if len(audio_data.shape) > 1:
            audio_data = np.mean(audio_data, axis=1)
        
        volume_norm = np.linalg.norm(audio_data) / np.sqrt(len(audio_data))
        if volume_norm > 0.01:
            self.log(f"Уровень звука: {volume_norm:.2f}")
        
        self.audio_queue.put(audio_data.tobytes())
        return (in_data, pyaudio.paContinue)
    
    def process_audio(self):
        # Инициализация модели Vosk
        model = Model("model")
        recognizer = KaldiRecognizer(model, 16000)
        recognizer.SetWords(True)
        
        accumulated_text = ""
        last_send_time = time.time()
        
        while self.running:
            try:
                data = self.audio_queue.get(timeout=1)
                
                if recognizer.AcceptWaveform(data):
                    result = json.loads(recognizer.Result())
                    if result["text"]:
                        self.log(f"Распознано: {result['text']}")
                        accumulated_text += result["text"] + " "
                else:
                    partial_result = json.loads(recognizer.PartialResult())
                    if partial_result["partial"]:
                        self.log(f"Частично распознано: {partial_result['partial']}")
                
                # Отправляем накопленный текст нейросети каждые 10 секунд
                current_time = time.time()
                if current_time - last_send_time >= 10 and accumulated_text:
                    self.text_queue.put(accumulated_text)
                    accumulated_text = ""
                    last_send_time = current_time
                    
            except queue.Empty:
                continue
    
    def process_text(self):
        while self.running:
            try:
                text = self.text_queue.get(timeout=1)
                if text:
                    # Отправляем текст нейросети в отдельном потоке
                    threading.Thread(target=self.get_ai_response, args=(text,)).start()
            except queue.Empty:
                continue
    
    def get_ai_response(self, text):
        try:
            # Формируем контекст
            context_prompt = self.initial_prompt + "\n\n"
            
            if self.context:
                context_prompt += "Предыдущие записи ассистентов:\n"
                for i, prev_text in enumerate(self.context, 1):
                    context_prompt += f"{i}. {prev_text}\n"
            
            context_prompt += f"\nНовая запись ассистента: {text}\n\n"
            context_prompt += """Пожалуйста, дай краткий комментарий (1-2 предложения) о том, что происходит в видео, 
учитывая все предыдущие записи. Помни, что записи могут быть неполными или содержать ошибки. Тебе нужно как бы представить, что ты пишешь коментарий под видео."""
            
            response, _ = self.chat_app.send_message(context_prompt)
            
            if response:
                # Обновляем контекст
                self.context.append(text)
                if len(self.context) > self.max_context_length:
                    self.context.pop(0)
                
                # Форматируем вывод
                self.ai_comment(f"Запись ассистента: {text}\nКомментарий к видео: {response}\n")
        except Exception as e:
            self.log(f"Ошибка при получении ответа от нейросети: {e}")
    
    def start_threads(self):
        # Запускаем потоки для обработки аудио и текста
        self.audio_thread = threading.Thread(target=self.process_audio)
        self.text_thread = threading.Thread(target=self.process_text)
        
        self.audio_thread.daemon = True
        self.text_thread.daemon = True
        
        self.audio_thread.start()
        self.text_thread.start()
    
    def stop(self):
        self.running = False
        self.root.quit()

def find_recording_device():
    """Находит устройства для записи системного звука"""
    p = pyaudio.PyAudio()
    devices = []
    
    for i in range(p.get_device_count()):
        device_info = p.get_device_info_by_index(i)
        if device_info['maxInputChannels'] > 0 and (
            'CABLE' in device_info['name'] or 
            'Stereo Mix' in device_info['name'] or
            'What U Hear' in device_info['name'] or
            'Wave Out Mix' in device_info['name']
        ):
            devices.append(i)
    
    return p, devices

def main():
    # Создаем главное окно
    root = tk.Tk()
    app = AudioApp(root)
    
    # Ищем устройства для записи
    p, devices = find_recording_device()
    
    if not devices:
        app.log("Устройства для записи системного звука не найдены.")
        app.log("\nИнструкция по настройке:")
        app.log("1. Установите Virtual Audio Cable с https://vb-audio.com/Cable/")
        app.log("2. В настройках звука Windows:")
        app.log("   - Правый клик на иконке звука в трее")
        app.log("   - Выберите 'Звуки'")
        app.log("   - В разделе 'Воспроизведение' выберите 'CABLE Input'")
        app.log("   - Правый клик -> Свойства -> Вкладка 'Прослушивание'")
        app.log("   - Включите 'Прослушивать с данного устройства'")
        app.log("   - Выберите ваши основные динамики/наушники")
        app.log("   - Нажмите 'Применить' и 'ОК'")
        root.mainloop()
        return
    
    app.log("\nДоступные устройства:")
    for i, device_index in enumerate(devices):
        device_info = p.get_device_info_by_index(device_index)
        app.log(f"{i}: {device_info['name']}")
    
    try:
        choice = int(input("Введите номер устройства: "))
        if choice < 0 or choice >= len(devices):
            app.log("Неверный номер устройства")
            root.mainloop()
            return
        device_index = devices[choice]
    except ValueError:
        app.log("Введите корректный номер")
        root.mainloop()
        return
    
    device_info = p.get_device_info_by_index(device_index)
    app.log(f"\nВыбрано устройство: {device_info['name']}")
    
    # Начало записи
    stream = p.open(format=pyaudio.paInt16,
                   channels=1,
                   rate=16000,
                   input=True,
                   input_device_index=device_index,
                   frames_per_buffer=1024,
                   stream_callback=app.audio_callback)
    
    try:
        stream.start_stream()
        app.log("\nЗапись начата. Ожидание звука...")
        root.mainloop()
    except KeyboardInterrupt:
        app.log("\nЗапись остановлена")
    finally:
        stream.stop_stream()
        stream.close()
        p.terminate()

if __name__ == "__main__":
    main()
