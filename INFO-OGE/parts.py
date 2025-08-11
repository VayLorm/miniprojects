from itertools import permutations

# Создаем пустой словарь для хранения фрагментов IP-адреса
l = {}

# Запрашиваем у пользователя значения для каждой буквы
print("Введите фрагменты IP-адреса:")
for letter in ["А", "Б", "В", "Г"]:
    value = input(f"Введите значение для фрагмента {letter}: ")
    l[letter] = value

# Создаем пустой список для хранения результатов
result_list = []
# Словарь для хранения соответствия IP-адресов и последовательности букв
ip_to_letters = {}

# Перебираем все возможные перестановки ключей словаря l
for perm in permutations(l.keys(), len(l)):
    # Получаем значения для текущей перестановки букв
    values = [l[letter] for letter in perm]
    
    # Проверяем, что все элементы в перестановке уникальны
    if len(set(values)) == len(values):
        # Объединяем значения в одну строку
        combined = ''.join(values)
        if not combined.startswith('.'):
            result_list.append(combined)
            # Сохраняем соответствие IP-адреса и последовательности букв
            ip_to_letters[combined] = ''.join(perm)

valid_ips = []
# Проверяем каждый IP-адрес
for result in result_list:
    parts = result.split('.')
    is_valid = True
    
    # Проверяем, что получилось ровно 4 части
    if len(parts) != 4:
        continue
        
    for part in parts:
        if not part or not part.isdigit() or int(part) > 255:
            is_valid = False
            break
            
    if is_valid:
        valid_ips.append(result)
        print(f"\nНайден корректный IP-адрес: {result}")
        print(f"Последовательность букв: {ip_to_letters[result]}")

if not valid_ips:
    print("\nКорректных IP-адресов не найдено")
