import os

def modify_file(filename):
    try:
        with open(filename, 'r+') as file:
            lines = file.readlines()
            file.seek(0)  # Перемещаем курсор в начало файла
            for line in lines:
                line = line.rstrip()  # Удаляем все пробелы в конце строки
                if line:  # Если строка не пуста
                    line += ' +proxy\n'  # Добавляем пробел и "+proxy"
                else:
                    line += '+proxy\n'  # Если строка пуста, добавляем "+proxy" без пробела
                file.write(line)
            file.truncate()  # Удаляем остаток файла после курсора
        print(f"Файл {filename} успешно модифицирован.")
    except Exception as e:
        print(f"Ошибка при обработке файла {filename}: {e}")

def main():
    print("Программа для добавления '+proxy' к строкам в файлах .txt")
    
    # Запрашиваем у пользователя директорию
    directory = input("Введите путь к директории: ")
    
    # Проверяем, существует ли директория
    if not os.path.exists(directory):
        print("Директория не найдена. Проверьте путь.")
        return
    
    # Обрабатываем все .txt файлы в директории
    for filename in os.listdir(directory):
        if filename.endswith(".txt"):
            filepath = os.path.join(directory, filename)
            modify_file(filepath)

if __name__ == "__main__":
    main()
