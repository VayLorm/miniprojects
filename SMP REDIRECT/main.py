import asyncio
import logging

# Конфигурация
REMOTE_HOST = 'ip_here'  # IP основного сервера
REMOTE_PORT = 25566              # Порт основного сервера
PROXY_PORT = 25565               # Порт прокси-сервера

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def handle_client(reader, writer):
    try:
        # Подключение к удалённому серверу
        remote_reader, remote_writer = await asyncio.open_connection(REMOTE_HOST, REMOTE_PORT)
        logging.info(f'Подключение установлено: {writer.get_extra_info("peername")} -> {REMOTE_HOST}:{REMOTE_PORT}')

        async def forward_data(source, destination):
            while True:
                data = await source.read(4096)
                if not data:
                    break
                destination.write(data)
                await destination.drain()
                logging.info(f'Передано {len(data)} байт данных')

        # Запускаем задачи для перенаправления данных между клиентом и удалённым сервером
        await asyncio.gather(
            forward_data(reader, remote_writer),
            forward_data(remote_reader, writer),
        )

    except ConnectionRefusedError:
        logging.error(f'Не удалось подключиться к {REMOTE_HOST}:{REMOTE_PORT}')
        writer.write('Ошибка: не удалось подключиться к удалённому серверу.\n'.encode('utf-8'))
        await writer.drain()
    except Exception as e:
        logging.error(f'Ошибка: {e}')
    finally:
        writer.close()
        await writer.wait_closed()
        if 'remote_writer' in locals():
            remote_writer.close()
            await remote_writer.wait_closed()
        logging.info('Соединение закрыто')

async def main():
    server = await asyncio.start_server(handle_client, '0.0.0.0', PROXY_PORT)
    async with server:
        logging.info(f'Прокси-сервер слушает на порту {PROXY_PORT}')
        await server.serve_forever()

if __name__ == '__main__':
    asyncio.run(main())
