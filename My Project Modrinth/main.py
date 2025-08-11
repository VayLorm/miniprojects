import requests
import json
import zipfile
import os
import shutil
import logging
import glob

# Настройка логирования
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# Создаем обработчик для записи логов в файл
file_handler = logging.FileHandler("app.log")
file_handler.setLevel(logging.DEBUG)

# Создаем обработчик для вывода логов в консоль
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# Создаем форматтер и добавляем его к обработчикам
formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

# Добавляем обработчики к логгеру
logger.addHandler(file_handler)
logger.addHandler(console_handler)

LOADER = "minecraft"
VERSION = "1.21"

def get_avalable_mod(url, version=VERSION, loader=LOADER):
    result = requests.get(url).json()
    versions = requests.get(url + "/version").json()
    found = False
    for i in versions:
        if version in i["game_versions"] and loader in i["loaders"]:
            logging.warning(
                f"Найдена версия: {i['game_versions']}, загрузчик: {i['loaders']}, URL: {i['files'][0]['url']}"
            )
            found = True
            # Обнулим содержимое файла url.txt
            with open("url.txt", "a") as f:
                f.write(i["files"][0]["url"] + "\n")
            return
    if not found:
        logging.warning(
            f"Не найдено вашей версии у мода {result['title']}. Доступны только версии: {result['game_versions']}, {result['loaders']}"
        )
        loaders = []
        for i in versions:
            if VERSION in i["game_versions"]:
                for loader in i["loaders"]:
                    if loader not in loaders: loaders.append(loader)
        if loaders:
            logging.warning(f"Ваша версия этого мода есть, но под неё нужен другой загрузчик. Доступные: {loaders}")
        else:
            logging.warning(
                f"Ваша версия мода \"{result['title']}\" не найдена =( \nДоступные версии: {result['game_versions']}"
            )

def index_for(data=None):
    if not data:
        logging.error("Не было найдено данных либо загрузились неверно.")
        raise Exception("Не было найдено данных либо загрузились неверно.")
    if not data["files"]:
        logging.error("Неправильный индекс в mrpack. Нету модов.")
        raise Exception("Неправильный индекс в mrpack. Нету модов.")
    logging.info(f"Имя сборки: {data['name']} {data['dependencies']['minecraft']}")
    # VERSION = data["dependencies"]["minecraft"]
    logging.info(f"VERSION: {VERSION}")
    if data["dependencies"].get("forge"):
        logger.info(f"Forge {data['dependencies']['forge']}")
        LOADER = "forge"
    if data["dependencies"].get("fabric"):
        logging.info(f"Fabric {data['dependencies']['fabric']}")
        LOADER = "fabric"
    if data["dependencies"].get("neoforge"):
        logging.info(f"NeoForge {data['dependencies']['neoforge']}")
        LOADER = "neoforge"
    open("url.txt", "w").close()
    for i in data["files"]:
        download_url = i["downloads"][0]
        mod_id = download_url.split("/")[4]
        get_avalable_mod(
            "https://api.modrinth.com/v2/project/" + mod_id, VERSION, LOADER
        )


def extract_zip(filepath):
    temp_dir = "temp"
    try:
        with zipfile.ZipFile(filepath, "r") as zip_ref:
            zip_ref.extractall(temp_dir)
    except Exception as e:
        logging.error(f"Произошла непредвиденная ошибка: {e}")
        raise Exception(f"Произошла непредвиденная ошибка: {e}")
    try:
        with open(
            os.path.join(temp_dir, "modrinth.index.json"), "r", encoding="utf-8"
        ) as file:
            data = json.load(file)
    except FileNotFoundError:
        logging.error(f"Файл '{filepath}' не найден.")
        raise Exception(f"Файл '{filepath}' не найден.")
    except json.JSONDecodeError as e:
        logging.error(f"Ошибка декодирования JSON: {e}")
        raise Exception(f"Ошибка декодирования JSON: {e}")
    except UnicodeDecodeError as e:
        logging.error(f"Ошибка кодировки: {e}")
        raise Exception(f"Ошибка кодировки: {e}")
    except Exception as e:
        logging.error(f"Произошла непредвиденная ошибка: {e}")
        raise Exception(f"Произошла непредвиденная ошибка: {e}")
    os.remove(os.path.join(temp_dir, "modrinth.index.json"))
    for filename in os.listdir(temp_dir):
        file_path = os.path.join(temp_dir, filename)
        try:
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.unlink(file_path)
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path)
        except Exception as e:
            logging.error(f"Failed to delete {file_path}. Reason: {e}")
    os.rmdir(temp_dir)
    return data


"""
list_of_versions = ["1.20.1", "1.19.2", "1.20", "1.21", "1.21.4", "1.20.4", "1.18", "1.18"]
VERSION = input("Версия майнкрафта: ").lower().strip()
if VERSION not in list_of_versions:
    logging.error(f"Версия {VERSION} не поддерживается.")
    raise Exception(f"Версия {VERSION} не поддерживается.")
"""

# Обнаружение какого либо mrpack в папке со скриптом
mrpack_files = glob.glob("*.mrpack")
if mrpack_files:
    logging.warning("Обнаружены файлы с расширением .mrpack. Запуск из них.")
    for i, file in enumerate(mrpack_files):
        logging.warning(f"{i+1}. {file}")
    choice = int(input("Выберите файл для запуска: "))
    index_for(extract_zip(mrpack_files[choice - 1]))
    i = input("Скачать доступные для скачивания моды в папку? (y/n): ").lower().strip()
    if i == "y":
        if os.path.exists("mods"):
            shutil.rmtree("mods")
            os.mkdir("mods")
        elif not os.path.exists("mods"):
            os.mkdir("mods")
        with open("url.txt", "r") as f:
            for i in f:
                url = i.strip()
                r = requests.get(url)
                with open(os.path.join("mods", url.split("/")[-1]), "wb") as f:
                    f.write(r.content)
    else:
        logging.info("Выход из программы.")
        exit()
else:
    FILE_PATH = input("Введите путь к .mrpack: ")
    if not os.path.exists(FILE_PATH):
        logging.error(f"Файл '{FILE_PATH}' не найден.")
        raise Exception(f"Файл '{FILE_PATH}' не найден.")
    if not FILE_PATH.endswith(".mrpack"):
        logging.error(f"Файл '{FILE_PATH}' не является разрешением .mrpack.")
        raise Exception(f"Файл '{FILE_PATH}' не является разрешением .mrpack.")

index_for(extract_zip("ultimate-performance.mrpack"))
i = input("Скачать доступные для скачивания моды в папку? (y/n): ").lower().strip()
if i == "y":
    if os.path.exists("mods"):
        shutil.rmtree("mods")
        os.mkdir("mods")
    elif not os.path.exists("mods"):
        os.mkdir("mods")
    with open("url.txt", "r") as f:
        for i in f:
            url = i.strip()
            r = requests.get(url)
            with open(os.path.join("mods", url.split("/")[-1]), "wb") as f:
                f.write(r.content)
else:
    logging.info("Выход из программы.")
