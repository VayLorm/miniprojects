import asyncio
import nest_asyncio
from winsdk.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as MediaManager
from pypresence import Presence
import time
from loguru import logger
import sys

# Применяем nest_asyncio для разрешения вложенных циклов событий
nest_asyncio.apply()

# Настройка логирования для вывода в консоль
logger.remove()  # Удаляем стандартный обработчик
logger.add(sys.stderr, level="DEBUG", format="<green>{time:YYYY-MM-DD at HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{message}</cyan>")

TARGET_ID = "brave.exe"  # Замените на ID вашего приложения, если нужно
CLIENT_ID = '1187409501297586218'  # Замените на ваш Client ID из Discord Developer Portal

async def get_media_info():
    logger.debug("Запрос информации о медиа...")
    sessions = await MediaManager.request_async()
    current_session = sessions.get_current_session()
    if current_session.source_app_user_model_id: print(current_session.source_app_user_model_id)
    
    if current_session and current_session.source_app_user_model_id == TARGET_ID:
        info = await current_session.try_get_media_properties_async()
        info_dict = {attr: getattr(info, attr) for attr in dir(info) if not attr.startswith('_')}
        info_dict['genres'] = list(info_dict['genres'])
        logger.info(f"Получена информация о медиа: {info_dict}")
        return info_dict
    
    logger.warning("Нет активной медиа-сессии или приложение не соответствует TARGET_ID.")
    return None

async def update_rpc(presence):
    last_media_info = {'album_artist': '', 'album_title': '', 'album_track_count': 0, 'artist': '', 'genres': [], 'subtitle': '', 'title': '', 'track_number': 0}
    while True:
        media_info = await get_media_info()
        if media_info:
            if last_media_info["title"] != media_info["title"]:
                logger.debug("Обновляем статус в Discord...")
                presence.update(
                    state=f"Слушает: {media_info['title']}",
                    details=f"Исполнитель: {media_info['artist']}",
                    large_image="your_image_key",  # Замените на ключ изображения для Discord
                    small_image="your_small_image_key",  # Замените на ключ маленького изображения для Discord
                    start=time.time()
                )
                logger.info("Статус обновлён.")
            else:
                logger.info("Данные совпадают с предыдущими")
        else:
            logger.debug("Очистка статуса в Discord...")
            presence.clear()
        await asyncio.sleep(10)  # Обновляем каждые 10 секунд
        last_media_info = media_info

if __name__ == '__main__':
    logger.info("Подключение к Discord...")
    presence = Presence(CLIENT_ID)
    presence.connect()
    logger.info("Подключение успешно.")

    loop = asyncio.get_event_loop()  # Получаем текущий цикл событий
    try:
        loop.create_task(update_rpc(presence))  # Запускаем update_rpc как задачу
        logger.info("Запуск обновления статуса...")
        loop.run_forever()  # Запускаем цикл событий
    except KeyboardInterrupt:
        logger.info("Остановка программы...")
        presence.clear()
