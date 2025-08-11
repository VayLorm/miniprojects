import requests
import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple

class ChatApp:
    def __init__(self):
        self.base_url = "https://api.intelligence.io.solutions/api/v1"
        self.headers = {
            "accept": "application/json",
            "Authorization": "Bearer io-v2-eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJvd25lciI6IjdhZWViNzNhLTU2ZjctNGFmZC05OTBkLTc0MThkZjJhNDE2YyIsImV4cCI6NDg5NzIyNTY0Nn0.BC3izLGX7PGPeUx0bWp76aNxA80B01lISnJWUwbIUqc0ZTVeEl7BtI7Z6HbBmeLwV9UAwTD-gMtcnap_kD8MTA"
        }
        self.current_model = None
        self.chat_history = []
        self.chats_dir = "chats"
        self.total_tokens = 0
        self._ensure_chats_directory()

    def _ensure_chats_directory(self):
        if not os.path.exists(self.chats_dir):
            os.makedirs(self.chats_dir)

    def get_available_models(self) -> List[str]:
        """Получить список доступных моделей"""
        response = requests.get(f"{self.base_url}/models", headers=self.headers)
        if response.status_code == 200:
            return [model['id'] for model in response.json()['data']]
        return []

    def set_model(self, model_id: str) -> bool:
        """Установить текущую модель"""
        available_models = self.get_available_models()
        if model_id in available_models:
            self.current_model = model_id
            return True
        return False

    def send_message(self, message: str) -> Tuple[Optional[str], Dict[str, int]]:
        """Отправить сообщение и получить ответ"""
        if not self.current_model:
            return "Сначала выберите модель!", {}

        data = {
            "model": self.current_model,
            "messages": self.chat_history + [{"role": "user", "content": message}]
        }

        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=self.headers,
            json=data
        )

        if response.status_code == 200:
            response_data = response.json()
            assistant_message = response_data['choices'][0]['message']['content']
            
            # Получаем информацию о токенах
            usage = response_data.get('usage', {})
            prompt_tokens = usage.get('prompt_tokens', 0)
            completion_tokens = usage.get('completion_tokens', 0)
            total_tokens = usage.get('total_tokens', 0)
            
            # Обновляем общее количество токенов
            self.total_tokens += total_tokens
            
            # Добавляем сообщения в историю
            self.chat_history.append({"role": "user", "content": message})
            self.chat_history.append({"role": "assistant", "content": assistant_message})
            
            return assistant_message, {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "total_all_tokens": self.total_tokens
            }
        return None, {}

    def save_chat(self, filename: Optional[str] = None) -> str:
        """Сохранить текущий чат"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"chat_{timestamp}.json"
        
        filepath = os.path.join(self.chats_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump({
                "model": self.current_model,
                "history": self.chat_history,
                "total_tokens": self.total_tokens
            }, f, ensure_ascii=False, indent=2)
        
        return filepath

    def load_chat(self, filename: str) -> bool:
        """Загрузить сохраненный чат"""
        filepath = os.path.join(self.chats_dir, filename)
        if not os.path.exists(filepath):
            return False

        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            self.current_model = data['model']
            self.chat_history = data['history']
            self.total_tokens = data.get('total_tokens', 0)
        
        return True

    def clear_chat(self):
        """Очистить историю чата"""
        self.chat_history = []
        self.total_tokens = 0

    def get_saved_chats(self) -> List[str]:
        """Получить список сохраненных чатов"""
        return [f for f in os.listdir(self.chats_dir) if f.endswith('.json')] 