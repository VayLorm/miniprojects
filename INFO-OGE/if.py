# Исходная строка
stR = "(2, –2); (5, 3); (14, 1); (–12, 5); (5, 7); (10, 3); (8, 2); (3, 0); (–4, 9)"
stR = stR.replace('–', '-')
stR = stR.replace(' ', ' ')
stR = stR.replace(' ', ' ')
stR = stR.replace('−', '-')
points = [list(map(int, point.strip('()').split(','))) for point in stR.split('; ')]
yes = 0
no = 0
for s, k in points: 
    t = k
    if not (s > -4) or (t < 3):
        yes += 1
        print(f"Для точки ({s}, {k}): ДА")
    else:
        no += 1
        print(f"Для точки ({s}, {k}): НЕТ")
print(f"ДА: {yes} НЕТ: {no}")