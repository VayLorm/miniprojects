from seleniumwire.undetected_chromedriver.v2 import Chrome, ChromeOptions
import time
import pickle

default_link = "url"

if __name__ == "__main__":
    link = input("Ссылка стрима (Enter для default): ")
    if link == "":
        link = default_link
    options = {}
    chrome_options = ChromeOptions()
    chrome_options.add_argument('--ignore-certificate-errors')
    chrome_options.add_argument('--user-data-dir=C:/chrome/user_data')  # Укажите путь к пользовательским данным
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--incognito")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.binary_location = r"C:\chrome\chrome.exe"
    
    browser = Chrome(
        seleniumwire_options=options, 
        options=chrome_options, 
        driver_executable_path='C:/chrome/chromedriver.exe'
    )
    
    # Открываем YouTube
    browser.get(link)
    
    time.sleep(30)  # Ожидание загрузки страницы
    
    # Загружаем cookies из файла
    with open('test_cookies.pkl', 'rb') as f:
        cookies = pickle.load(f)
        print(cookies)

    for cookie in cookies:
        browser.add_cookie({'name': cookie['name'], 'value': cookie['value'], 'domain': cookie['domain']})

    browser.refresh()  # Обновляем страницу для применения cookies
    time.sleep(30)

    # Отправка сообщения в чат
    message = "Всем привет!"  # Замените на ваше сообщение

    try:
        # Находим поле ввода чата
        chat_input_xpath = "//div[contains(@class, 'yt-live-chat-text-input-field-renderer')]"
        chat_input = browser.find_element("xpath", chat_input_xpath)
        
        # Вводим сообщение
        chat_input.send_keys(message)
        
        # Находим кнопку отправки и кликаем по ней
        send_button_xpath = "//button[@aria-label='Отправить']"
        send_button = browser.find_element("xpath", send_button_xpath)
        send_button.click()

        print("Сообщение отправлено!")
    
    except Exception as e:
        print(f"Ошибка при отправке сообщения: {e}")

    input("Нажмите Enter для выхода.")  # Ожидание проверки входа
    browser.close()