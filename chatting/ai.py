import g4f

g4f.debug.logging = True  # включить логирование
g4f.check_version = False  # отключить автоматическую проверку версии

# Пример пользовательского запроса (можно заменить на любой другой)
user_input = "Какой сегодня день?"

def ai_answer():
    response = g4f.ChatCompletion.create(
        model="llama7b-v2-chat",
        messages=[{"role": "user", "content": f"{user_input} (prosím, odpovedz v slovenčine a priateľskom tóne.)"}],
    )
    return response