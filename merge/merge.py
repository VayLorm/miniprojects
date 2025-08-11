import os

def merge_files(directory, output_file):
    try:
        with open(output_file, 'w') as output:
            for filename in os.listdir(directory):
                if filename.endswith(".log"):
                    filepath = os.path.join(directory, filename)
                    with open(filepath, 'r') as file:
                        output.write(file.read())  # Добавляем два перевода строки между файлами
        print(f"Файлы успешно объединены и сохранены как {output_file}")
    except Exception as e:
        print(f"Ошибка при объединении файлов: {e}")

def main():
    print("Программа для объединения всех .txt файлов в директории")
    
    # Запрашиваем у пользователя директорию
    directory = input("Введите путь к директории: ")
    
    # Проверяем, существует ли директория
    if not os.path.exists(directory):
        print("Директория не найдена. Проверьте путь.")
        return
    
    # Запрашиваем у пользователя имя выходного файла
    output_file = input("Введите имя выходного файла (по умолчанию: merged.txt): ")
    if not output_file:
        output_file = 'merged.txt'
    
    # Выполняем объединение файлов
    merge_files(directory, output_file)

if __name__ == "__main__":
    main()
