# Исходная строка
stR = "(13, 2); (11, 12); (-12, 12); (2, -2); (-10, -10); (6, -5); (2, 8); (9, 10); (1, 13)"
stR = stR.replace('−', '-')
stR = stR.replace(' ', ' ')

points = [list(map(int, point.strip('()').split(','))) for point in stR.split('; ')]

def check_pairs(A, points):
    yes_count = 0
    for s, t in points:
        if s > A or t > 12:
            yes_count += 1
    return yes_count

yes = 0
no = 0
count_valid_A = 0
yes_or_no = input("Введите ДА или НЕТ: ")
count = int(input(f"Введите, сколько раз программа должна вывести {yes_or_no}: "))
numbers = []
correct_A = []

# Включать автоперебор значений A с -30 до 30?
auto_A = input("Включить автоперебор значений A с -30 до 30? (y/n): ")

if auto_A == "y":
    for A in range(-30, 31):
        yes_count = check_pairs(A, points)
        if yes_or_no == "ДА" and yes_count == count:
            correct_A.append(A)
            count_valid_A += 1
        elif yes_or_no == "НЕТ" and (len(points) - yes_count) == count:
            correct_A.append(A)
            count_valid_A += 1
        
        print(f"Для A = {A}:")
        for s, t in points:
            if s > A or t > 12:
                print(f"Для точки ({s}, {t}): ДА")
            else:
                print(f"Для точки ({s}, {t}): НЕТ")
        print(f"ДА: {yes_count} НЕТ: {len(points) - yes_count}")

elif auto_A == "n":
    while True:
        try:
            A = int(input("Введите A: "))
            if A not in numbers:
                numbers.append(A)
                yes_count = check_pairs(A, points)
                
                for s, t in points:
                    if s > A or t > 12:
                        print(f"Для точки ({s}, {t}): ДА")
                    else:
                        print(f"Для точки ({s}, {t}): НЕТ")
                print(f"ДА: {yes_count} НЕТ: {len(points) - yes_count}")
                
                if yes_or_no == "ДА" and yes_count == count:
                    correct_A.append(A)
                    count_valid_A += 1
                elif yes_or_no == "НЕТ" and (len(points) - yes_count) == count:
                    correct_A.append(A)
                    count_valid_A += 1
            else:
                print("Это значение уже введено")
            print(f"Подходящих значений A: {count_valid_A}")
        except KeyboardInterrupt:
            break

print(f"Всего значений A, при которых программа печатает '{yes_or_no}' {count} раз(а): {count_valid_A}")
if correct_A:
    print(f"Подходящие значения A: {correct_A}")
    min_A = input("Хотите узнать минимальное значение A? (y/n): ")
    if min_A == "y":
        print(f"Минимальное значение A: {min(correct_A)}")
    max_A = input("Хотите узнать максимальное значение A? (y/n): ")
    if max_A == "y":
        print(f"Максимальное значение A: {max(correct_A)}")
