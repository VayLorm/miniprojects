

data = {
    "mon2.mineream.ru/<unresolved>:25610": 215,
    "188.127.241.247/<unresolved>:25610": 28,
    "game.mineream.ru/<unresolved>:25610": 22,
    "mon3.mineream.ru/<unresolved>:25610": 3,
    "mon1.mineream.ru/<unresolved>:25610": 794,
    "hotmc.mineream.ru/<unresolved>:25565": 3,
    "r13.joinserver.xyz/<unresolved>:25610": 1003,
    "game1.mineream.ru/<unresolved>:25610": 652,
    "mon4.mineream.ru/<unresolved>:25610": 1,
    "mon6.mineream.ru/<unresolved>:25610": 1
}
replacement_map = {
    "hotmc.mineream.ru": ["mon1.mineream.ru", "hotmc.mineream.ru"],
    "mcforum.mineream.ru": ["mon6.mineream.ru"],
    "mctop.mineream.ru": ["mon3.mineream.ru"],
    "mineserv.mineream.ru": ["mon5.mineream.ru"],
    "mister.mineream.ru": ["mon2.mineream.ru"],
    "other.mineream.ru": ["game2.mineream.ru"],
    "play.mineream.ru": ["game1.mineream.ru", "game.mineream.ru"],
    "topcraft.mineream.ru": ["mon4.mineream.ru"],
    "mineream.aboba.host": ["r13.joinserver.xyz"],
    "Подключение напрямую": ["188.127.241.247"],
}
cleaned_data = {
    key.split('/')[0].replace('/<unresolved>', ''): value 
    for key, value in data.items()
}
combined_data = {}
for host, visits in cleaned_data.items():
    for main_host, aliases in replacement_map.items():
        if host in aliases:
            combined_data[main_host] = combined_data.get(main_host, 0) + visits
            break
    else:
        combined_data[host] = combined_data.get(host, 0) + visits
total_visits = sum(combined_data.values())
sorted_combined_data = sorted(combined_data.items(), key=lambda item: item[1], reverse=True)
print("Статистика по заходам на хосты:")
for host, visits in sorted_combined_data:
    percentage = (visits / total_visits) * 100 if total_visits > 0 else 0
    print(f"{host}: {visits} заходов ({percentage:.2f}%)")