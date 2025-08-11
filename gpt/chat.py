from chat_app import ChatApp
import os
import sys

def print_help():
    print("\nДоступные команды:")
    print("  /help - Показать это сообщение")
    print("  /models - Показать доступные модели")
    print("  /model <id> - Выбрать модель")
    print("  /save [имя_файла] - Сохранить текущий чат")
    print("  /load <имя_файла> - Загрузить сохраненный чат")
    print("  /chats - Показать список сохраненных чатов")
    print("  /clear - Очистить историю чата")
    print("  /tokens - Показать общее количество использованных токенов")
    print("  /exit - Выйти из программы")
    print("\nДля отправки сообщения просто введите текст")

def print_tokens_info(tokens_info: dict):
    print("\nИспользовано токенов:")
    print(f"  Промпт: {tokens_info['prompt_tokens']}")
    print(f"  Ответ: {tokens_info['completion_tokens']}")
    print(f"  Всего в этом сообщении: {tokens_info['total_tokens']}")
    print(f"  Всего за сессию: {tokens_info['total_all_tokens']}")

def main():
    app = ChatApp()
    print("Добро пожаловать в чат с ИИ!")
    print("Введите /help для просмотра доступных команд")
    
    while True:
        try:
            user_input = input("\nВы: ").strip()
            
            if not user_input:
                continue
                
            if user_input.startswith('/'):
                command = user_input.split()[0]
                
                if command == '/help':
                    print_help()
                    
                elif command == '/models':
                    models = app.get_available_models()
                    print("\nДоступные модели:")
                    for i, model in enumerate(models, 1):
                        print(f"{i}. {model}")
                        
                elif command == '/model':
                    try:
                        model_id = user_input.split()[1]
                        if app.set_model(model_id):
                            print(f"Модель {model_id} успешно выбрана")
                        else:
                            print("Ошибка: модель не найдена")
                    except IndexError:
                        print("Укажите ID модели")
                        
                elif command == '/save':
                    try:
                        filename = user_input.split()[1]
                        saved_path = app.save_chat(filename)
                    except IndexError:
                        saved_path = app.save_chat()
                    print(f"Чат сохранен в {saved_path}")
                    
                elif command == '/load':
                    try:
                        filename = user_input.split()[1]
                        if app.load_chat(filename):
                            print(f"Чат {filename} успешно загружен")
                        else:
                            print("Ошибка: файл не найден")
                    except IndexError:
                        print("Укажите имя файла")
                        
                elif command == '/chats':
                    chats = app.get_saved_chats()
                    if chats:
                        print("\nСохраненные чаты:")
                        for i, chat in enumerate(chats, 1):
                            print(f"{i}. {chat}")
                    else:
                        print("Нет сохраненных чатов")
                        
                elif command == '/clear':
                    app.clear_chat()
                    print("История чата очищена")
                    
                elif command == '/tokens':
                    print(f"\nОбщее количество использованных токенов: {app.total_tokens}")
                    
                elif command == '/exit':
                    print("До свидания!")
                    sys.exit(0)
                    
                else:
                    print("Неизвестная команда. Введите /help для просмотра доступных команд")
                    
            else:
                if not app.current_model:
                    print("Сначала выберите модель с помощью команды /model")
                    continue
                    
                response, tokens_info = app.send_message(user_input)
                if response:
                    print(f"\nИИ: {response}")
                    print_tokens_info(tokens_info)
                else:
                    print("Ошибка при получении ответа")
                    
        except KeyboardInterrupt:
            print("\nДо свидания!")
            sys.exit(0)
        except Exception as e:
            print(f"Произошла ошибка: {str(e)}")

if __name__ == "__main__":
    main() 

