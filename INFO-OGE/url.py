# Словарь с частями URL
"""l = {
    "А": ".net",
    "Б": "/",
    "В": "ftp",
    "Г": "spis",
    "Д": "://",
    "Е": "book",
    "Ж": ".xml"
}"""

l = {}

print("Сколько элементов вы хотите ввести?")
num_elements = int(input())

print("Введите части URL:")
for _ in range(num_elements):
    key = input("Введите ключ: ")
    value = input(f"Введите значение для {key}: ")
    l[key] = value

def get_url_from_combination():
    # Позволяем пользователю ввести комбинацию букв
    print("Введите комбинацию букв: ")
    combination = input().upper()
    
    # Собираем URL из введенных букв
    url = ""
    for letter in combination:
        if letter in l:
            url += l[letter]
        else:
            print(f"Предупреждение: Буква '{letter}' не найдена в словаре")
    
    return url

def main():
    # Оборачиваем в бесконечный цикл
    while True:
        # Показываем доступные части URL
        print("Доступные части URL:")
        for key, value in l.items():
            print(f"{key}: {value}")
    
        # Получаем и выводим собранный URL
        result = get_url_from_combination()
        print("\nПолученный URL:")
        print(result)

if __name__ == "__main__":
    main()

