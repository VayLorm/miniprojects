import time
import pickle
from seleniumwire import webdriver  # Импортируем webdriver из seleniumwire
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from seleniumwire.undetected_chromedriver.v2 import Chrome, ChromeOptions  # Импортируем undetected_chromedriver

email = "email"
password = "password"

if __name__ == "__main__":
    # Настройка опций Chrome
    options = {}
    chrome_options = ChromeOptions()
    chrome_options.add_argument('--ignore-certificate-errors')
    chrome_options.add_argument('--user-data-dir=hash')
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--incognito")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.binary_location = r"C:\chrome\chrome.exe"

    # Создаем экземпляр браузера с использованием undetected_chromedriver и selenium-wire
    driver = Chrome(seleniumwire_options=options, options=chrome_options, driver_executable_path='C:/chrome/chromedriver.exe')
    wait = WebDriverWait(driver, 30)  # Увеличиваем время ожидания до 30 секунд

    # Вход в Gmail
    driver.get('https://gmail.com')
    
    # Вводим email
    wait.until(EC.presence_of_element_located((By.XPATH, '//*[@id="identifierId"]'))).send_keys(email)
    wait.until(EC.presence_of_element_located((By.XPATH, '//*[@id="identifierNext"]/div/button'))).click()
    
    time.sleep(5)  # Ожидание загрузки страницы

    # Ожидание поля ввода пароля с проверкой состояния загрузки страницы
    wait.until(lambda driver: driver.execute_script("return document.readyState") == "complete")
    
    wait.until(EC.visibility_of_element_located((By.XPATH, '//*[@id="password"]/div[1]/div/div[1]/input'))).send_keys(password)
    wait.until(EC.presence_of_element_located((By.XPATH, '//*[@id="passwordNext"]/div/button'))).click()

    time.sleep(50)  # Ожидание завершения входа
    
    # Сохранение cookies
    driver.get('https://www.youtube.com')
    pickle.dump(driver.get_cookies(), open('test_cookies.pkl', 'wb'))
    print('Cookies saved successfully')

    time.sleep(10)
    input("Нажмите Enter для выхода...")
    driver.quit()