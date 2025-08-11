from PIL import Image
import os

def get_images_list(directory):
    """
    Возвращает список изображений в директории.
    
    :param directory: Путь к директории.
    :return: Список изображений.
    """
    images = []
    for filename in os.listdir(directory):
        if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff')):
            images.append(filename)
    return images

def compress_image(image_path, output_path, quality):
    with Image.open(image_path) as img:
        if img.mode == 'RGBA':
            img = img.convert('RGB')
        img.save(output_path, 'JPEG', optimize=True, quality=quality)
        return os.path.getsize(output_path)

def main():
    directory = '.'  # Текущая директория
    images = get_images_list(directory)
    
    if not images:
        print("В директории нет изображений.")
        return
    
    print("Список изображений:")
    for i, image in enumerate(images, start=1):
        print(f"{i}. {image}")
    
    while True:
        try:
            choice = int(input("Введите номер выбранного изображения: "))
            if 1 <= choice <= len(images):
                break
            else:
                print("Номер вне диапазона. Попробуйте еще раз.")
        except ValueError:
            print("Некорректный ввод. Введите номер.")
    
    selected_image = images[choice - 1]
    image_path = os.path.join(directory, selected_image)
    
    # Показываем исходный размер изображения
    initial_size = os.path.getsize(image_path)
    print(f"Исходный размер: {initial_size / (1024 * 1024):.2f} МБ")
    
    while True:
        try:
            quality = int(input("Введите качество сжатия (от 1 до 100): "))
            if 1 <= quality <= 100:
                break
            else:
                print("Качество должно быть от 1 до 100. Попробуйте еще раз.")
        except ValueError:
            print("Некорректный ввод. Введите число.")
    
    output_path = f"compressed_{selected_image}"
    
    # Сжимаем изображение с указанным качеством
    final_size = compress_image(image_path, output_path, quality)
    
    print(f"Окончательный размер: {final_size / (1024 * 1024):.2f} МБ")

if __name__ == "__main__":
    main()
