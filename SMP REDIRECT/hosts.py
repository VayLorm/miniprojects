import os

def add_host(ip_address, hostname):
    # Путь к файлу hosts
    hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
    
    # Проверка прав доступа
    if not os.access(hosts_path, os.W_OK):
        print("Не хватает прав для редактирования файла hosts. Запустите программу от имени администратора.")
        os.system("pause")
        return
    
    # Форматирование записи
    new_entry = f"{ip_address} {hostname}\n"
    
    # Проверка на наличие хоста
    try:
        with open(hosts_path, 'r') as hosts_file:
            lines = hosts_file.readlines()
            for line in lines:
                if hostname in line:
                    print(f"Запись для {hostname} уже существует: {line.strip()}")
                    os.system("pause")
                    return

    except Exception as e:
        print(f"Произошла ошибка при чтении файла: {e}")
        os.system("pause")
        return

    # Если запись не найдена, добавляем новую
    try:
        with open(hosts_path, 'a') as hosts_file:
            hosts_file.write(new_entry)
        print(f"Запись добавлена: {new_entry.strip()}")
        os.system("pause")
    except Exception as e:
        print(f"Произошла ошибка при записи в файл: {e}")
        os.system("pause")

# Пример использования
add_host("127.0.0.1", "smp.dikoland.proxy")
