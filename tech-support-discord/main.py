import nextcord
import json
from nextcord import Embed
from nextcord.ext import commands
import os
import re
import inspect


def custom_print(*args, **kwargs):
    # Получаем информацию о вызывающей функции
    frame = inspect.currentframe().f_back
    filename = frame.f_code.co_filename
    lineno = frame.f_lineno

    print(f"Вызов print() из файла {filename}, строка {lineno}:")
    print(*args, **kwargs)


# Загрузка
custom_print("Скрипт загружается, ждите...")

intents = nextcord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

CHANNEL_ID = 1256611020856623105
TRIGGER_LIST = [
    "срочно",
    "срочна",
    "ддос",
    "тпс",
    "краш",
    "DDoS",
    "DDOS",
    "ddos",
    "как можно скорее",
    "рейд",
    "рейдят",
]
ANSWER_MESSAGE = ("Тех. поддержка приняла ваше обращение и обрабатывает. Пожалуйста, подождите, вам отпишут в ЛС. (Для "
                  "этого оно должно быть открыто или начните ЛС сами с этим ботом.)\nСпасибо за внимание!")


class Channel:
    techId = 1256857119576166472
    profileId = 1256857713535619174
    minecraftId = 1256910785490194513
    discordId = 1256910923990302750
    ankettId = 1256855222840594484
    ankettConfirmedId = 1256855289525960775
    ankettDeclinedId = 1256856538803339286


class Role:
    techId = 1027631409227124876
    profileId = 1256920684714524713
    minecraftId = 1259833312088686602
    discordId = 1256921190413504564
    ankettId = 1256921338992525413


class Anketa:
    name = "1. Как к вам обращаться?"
    age = "2. Сколько вам лет?"
    description = "3. Расскажите немного о себе."
    license = "4. У вас лицензия или пиратка?"
    howFind = "5. Как вы узнали о нашем проекте?"
    goals = "6. Каковы ваши цели и намерения на проекте?"
    nickname = "7. Никнейм в игре."
    allList = [name, age, description, license, howFind, goals, nickname]

    class Tips:
        name = "Даниил"
        age = "Мне 20 лет."
        description = "Я очень дружелюбный, ..."
        license = "Пиратка"
        howFind = "На YouTube увидел..."
        goals = "Моя цель - завести друзей.."
        nickname = "Dan4ik_Surov"


class ProfileAnketa:
    name = "1. Имя (Как к вам обращаться?)"
    age = "2. Возраст (Сколько вам лет?)"
    description = "3. Пол (Мужчина/Женщина)"
    license = "4. Место жительства (Название города или деревни, либо координаты базы)"
    howFind = "5. Наличие брака (Да/Нет)"
    goals = "6. Скин (Особые признаки скина)"
    nickname = "7. Статус (Только для DL Elite)"
    allList = [name, age, description, license, howFind, goals, nickname]

    class Tips:
        name = "Даниил"
        age = "Мне 20 лет."
        description = "Мужской"
        license = "Город Админов"
        howFind = "Не замужем"
        goals = "Темный с синими.."
        nickname = "Сникерс"


@bot.event
async def on_ready():
    print(f"{bot.user.name} has connected to Discord!")
    # Получаем канал по ID
    channel = bot.get_channel(CHANNEL_ID)

    # Получаем последнее сообщение в канале
    messages = await channel.history(limit=1).flatten()
    if messages:
        # Удаляем последнее сообщение
        await messages[0].delete()
        print("Сообщения удалены")

    # Создаём постоянное сообщение с View
    channel = bot.get_channel(CHANNEL_ID)
    view = MyView()
    await channel.send("Выбери нужный пункт:", view=view)

    # Загружаем активные сообщения из JSON файла
    messages = read_messages()
    print("Начинаем восстановление сообщений...")
    channelAnkets = bot.get_channel(Channel.ankettId)
    for message_id, idOfUser in messages.copy().items():
        try:
            message = await channelAnkets.fetch_message(message_id)
            view = AnkettView(message)
            await message.edit(view=view)
            print("сообщение восстановлено!")
        except nextcord.errors.NotFound:
            # Удаляем сообщение из JSON файла, если оно не найдено
            print("сообщение не найдено")
            print("сообщение удалено из словаря")
            del messages[message_id]

    # Сохраняем обновленный JSON файл
    custom_print("изменяем сообщения")
    write_messages(messages)


@bot.slash_command(name="view_messages", description="Получить сообщения")
async def view_messages(interaction: nextcord.Interaction):
    messages = read_messages()
    result = ""
    for channel_id, channel_messages in messages.items():
        channel = bot.get_channel(channel_id)
        for message_id, idOfUser in channel_messages.items():
            message = await channel.fetch_message(message_id)
            result += message.jump_url + " \n"
    if result == "":
        result = "Сообщений нету."
    await interaction.response.send_message(result, ephemeral=True)


class MyView(nextcord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    @nextcord.ui.select(
        placeholder="Выбери что нибудь",
        min_values=1,
        max_values=1,
        options=[
            nextcord.SelectOption(label="Тех. часть", description="Окно по тех части"),
            nextcord.SelectOption(label="Профиль", description="Окно по части профиля"),
            nextcord.SelectOption(
                label="МФЦ", description="Окно заявки в МФЦ"
            ),
            nextcord.SelectOption(
                label="Проблема в дискорде", description="Тех. поддержка по дискорду"
            ),
            nextcord.SelectOption(
                label="Подать заявку на сервер",
                description="Здесь ты можешь подать заявку!",
            ),
        ],
    )
    async def select_callback(
        self, select: nextcord.ui.Select, interaction: nextcord.Interaction
    ):
        if select.values[0] == "Тех. часть":
            if interaction.user.get_role(1031211652831514754):
                await interaction.response.send_modal(techModal())
            else:
                await interaction.response.send_message("Вы не игрок!", ephemeral=True)
        elif select.values[0] == "Профиль":
            if interaction.user.get_role(1031211652831514754):
                await interaction.response.send_modal(profileModal())
            else:
                await interaction.response.send_message("Вы не игрок!", ephemeral=True)
        elif select.values[0] == "МФЦ":
            if interaction.user.get_role(1031211652831514754):
                await interaction.response.send_modal(minecraftModal())
            else:
                await interaction.response.send_message("Вы не игрок!", ephemeral=True)
        elif select.values[0] == "Проблема в дискорде":
            await interaction.response.send_modal(discordModal())
        elif select.values[0] == "Подать заявку на сервер":
            await interaction.response.send_modal(ankettModal1())


# =======================
# -----------> Моя функция для
# добавления информации
# =======================
def addField(embed, info):
    text = info[0]
    userId = info[1]
    userName = info[2]

    field1Name = "Пользователь"
    field1Value = f"<@{userId}> ({userName})"
    field2Name = "Причина"
    field2Value = text

    embed.add_field(name=field1Name, value=field1Value)
    embed.add_field(name=field2Name, value=field2Value)


# ==========================
# -------------> Выполняем то, что
# повторяется в каждом из Modal
# ==========================


async def pingIfNeeded(channel, text, idOfRole):
    for i in TRIGGER_LIST:
        if i.lower() in text.lower():
            await channel.send(f"<@&{idOfRole}>")


async def answerToUser(interaction):
    await interaction.response.send_message(ANSWER_MESSAGE, ephemeral=True)


# ==============|
# -------> Тех. часть |
# ==============|


class techModal(nextcord.ui.Modal):
    def __init__(self) -> None:
        super().__init__(title="Гос. услуги - Тех. Часть")
        self.text_input = nextcord.ui.TextInput(
            label="Напиши о своей проблеме/желанию подробнее",
            style=nextcord.TextInputStyle.paragraph,
            placeholder="Напиши вот сюда",
            required=True,
            max_length=1000,
        )
        self.add_item(self.text_input)

    async def callback(self, interaction: nextcord.Interaction):
        text = self.text_input.value
        userId = interaction.user.id
        userName = interaction.user.name
        userAvatar = interaction.user.avatar.url if interaction.user.avatar else None
        userInfo = [text, userId, userName]

        idOfChannel = Channel.techId
        idOfRole = Role.techId
        titleString = f"Обращение пользователя {userName}"

        channel = bot.get_channel(idOfChannel)
        embed = Embed(colour=nextcord.Colour.red(), title=titleString)
        embed.set_thumbnail(userAvatar)
        addField(embed, userInfo)
        await channel.send(embed=embed)
        await pingIfNeeded(channel, text, idOfRole)
        await answerToUser(interaction)


# =========|
# Профиль  |
# =========|
class profileModal(nextcord.ui.Modal):
    def __init__(self) -> None:
        super().__init__(title="Гос. услуги - Профиль")
        self.text_input = nextcord.ui.TextInput(
            label="Напиши о своей проблеме/желанию подробнее",
            style=nextcord.TextInputStyle.paragraph,
            placeholder="Напиши вот сюда",
            required=True,
            max_length=1000,
        )
        self.add_item(self.text_input)

    async def callback(self, interaction: nextcord.Interaction):
        # Обработка ввода текста
        text = self.text_input.value
        userId = interaction.user.id
        userName = interaction.user.name
        userAvatar = interaction.user.avatar.url if interaction.user.avatar else None
        userInfo = [text, userId, userName]

        idOfChannel = Channel.profileId
        titleString = f"Обращение пользователя {userName}"

        channel = bot.get_channel(idOfChannel)
        embed = Embed(colour=nextcord.Colour.red(), title=titleString)
        embed.set_thumbnail(userAvatar)
        addField(embed, userInfo)
        await channel.send(embed=embed)
        await answerToUser(interaction)


# =====================#
# Соц. Проблема в майне
# =====================#
class minecraftModal(nextcord.ui.Modal):
    def __init__(self) -> None:
        super().__init__(title="Гос. услуги - Заявка в МФЦ")
        self.text_input = nextcord.ui.TextInput(
            label="Напиши о своей проблеме/желанию подробнее",
            style=nextcord.TextInputStyle.paragraph,
            placeholder="Напиши вот сюда",
            required=True,
            max_length=1000,
        )
        self.add_item(self.text_input)

    async def callback(self, interaction: nextcord.Interaction):
        text = self.text_input.value
        userId = interaction.user.id
        userName = interaction.user.name
        userAvatar = interaction.user.avatar.url if interaction.user.avatar else None
        userInfo = [text, userId, userName]

        idOfChannel = Channel.minecraftId
        idOfRole = Role.minecraftId
        titleString = f"Обращение пользователя {userName}"

        channel = bot.get_channel(idOfChannel)
        embed = Embed(colour=nextcord.Colour.red(), title=titleString)
        embed.set_thumbnail(userAvatar)
        addField(embed, userInfo)
        await channel.send(embed=embed)
        await pingIfNeeded(channel, text, idOfRole)
        await answerToUser(interaction)


# ==============|
# Проблема в дс  |
# ==============|
class discordModal(nextcord.ui.Modal):
    def __init__(self) -> None:
        super().__init__(title="Гос. услуги - Дискорд")
        self.text_input = nextcord.ui.TextInput(
            label="Напиши о своей проблеме/желанию подробнее",
            style=nextcord.TextInputStyle.paragraph,
            placeholder="Напиши вот сюда",
            required=True,
            max_length=1000,
        )
        self.add_item(self.text_input)

    async def callback(self, interaction: nextcord.Interaction):
        text = self.text_input.value
        userId = interaction.user.id
        userName = interaction.user.name
        userAvatar = interaction.user.avatar.url if interaction.user.avatar else None
        userInfo = [text, userId, userName]

        idOfChannel = Channel.discordId
        idOfRole = Role.discordId
        titleString = f"Обращение пользователя {userName}"

        channel = bot.get_channel(idOfChannel)
        embed = Embed(colour=nextcord.Colour.red(), title=titleString)
        embed.set_thumbnail(userAvatar)
        addField(embed, userInfo)
        await channel.send(embed=embed)
        await pingIfNeeded(channel, text, idOfRole)
        await answerToUser(interaction)


# ================================#
# Метод для ответа на тех. поддержку
# ================================#


class Answer(nextcord.ui.Modal):
    def __init__(self, member=nextcord.Member):
        super().__init__("Ответ на вопрос")
        self.member = member
        self.answer = nextcord.ui.TextInput(
            label="Ответ пользователю",
            style=nextcord.TextInputStyle.paragraph,
            placeholder="Ответ на вопрос",
            required=True,
            max_length=1800,
        )
        self.add_item(self.answer)

    async def callback(self, ctx: nextcord.Interaction) -> None:
        member = self.member
        response = self.answer.value
        dm_channel = await member.create_dm()
        await dm_channel.send("Администрация отвечает: " + str(response))
        await dm_channel.send(
            f"TIP: Имей ввиду, чтобы продолжить разговор нужно будет написать самому администратору ({ctx.user.mention}), с пояснением что за вопрос у тебя был."
        )
        await ctx.send(f"Answer sent to {member.display_name}.")


@commands.has_permissions(administrator=True)
@bot.user_command(name="Ответить")
async def answer(ctx: nextcord.Interaction, member: nextcord.Member):
    modal = Answer(member)
    await ctx.response.send_modal(modal)


# =======|
# Заявки |
# =======|

# ==============#
# Нужные методы
# ==============#


def read_messages():
    try:
        with open("messages.json", "r") as file:
            print("\nПрочитан файл messages.json!\n")
            dictionary = json.load(file)
            print(dictionary)
            print("------")
            return dictionary
    except FileNotFoundError:
        print("File not found error!")
        return {}


def write_messages(data):
    with open("messages.json", "w") as file:
        json.dump(data, file, indent=3)
        print("\nЗаписаны данные в файл messages.json!")
        print(data, "\n")


def delete_message(message):
    messages = read_messages()
    message_id = message.id
    print(f"Message_id: {message_id}")
    if str(message_id) in messages:
        del messages[str(message_id)]
        print("Yes, we deleted it.")
    elif message_id in messages:
        del messages[message_id]
        print("Yes, we deleted it.")
    else:
        print("No. Not deleted.")
    write_messages(messages)


def shorten_string(text, max_length=10):
    if len(text) > max_length:
        return text[:max_length] + "..."
    else:
        return text


async def getUser(message_id):
    messages = read_messages()
    userId = messages.get(str(message_id), None)
    if userId == None:
        userId = messages.get(int(message_id), None)
        if userId == None:
            raise ValueError("Пользователь не найден!")
    user = await bot.fetch_user(userId)
    return user


async def getMessage(message_id):
    channel = bot.get_channel(Channel.ankettId)
    return await channel.fetch_message(int(message_id))


# =================#
# Кнопки для заявки
# =================#
class AnkettView(nextcord.ui.View):
    def __init__(self, message: nextcord.Message):
        super().__init__(timeout=None)
        self.message = message

    @nextcord.ui.button(label="✓ Принять", style=nextcord.ButtonStyle.green)
    async def button_callback1(
        self, button: nextcord.ui.Button, interaction: nextcord.Interaction
    ):
        message = self.message
        user = await getUser(message.id)
        custom_print("Получили пользователя!")
        dm = await bot.create_dm(user)
        channelChat = bot.get_channel(1031936941651931176)
        custom_print("Создано лс человеку!")
        try:
            await dm.send(embed=confirmEmbedGet(message.guild))
        except:
            await channelChat.send(content=f"<@{user.id}>", embed=confirmEmbedGet(message.guild), delete_after=10)
        custom_print("Отправили сообщение в лс!")
        await interaction.response.pong()
        channel = bot.get_channel(Channel.ankettConfirmedId)
        custom_print("Получили канал принятых заявок")
        new_content = (
            message.content
            + f"\n### ✓ Заявка принята пользователем {interaction.user.name}"
        )
        newMessage = await channel.send(content=new_content, embeds=message.embeds)
        await interaction.response.send_message(
            f"Вы приняли заявку: {newMessage.jump_url}", ephemeral=True
        )

        await message.delete()
        custom_print("Перенаправили сообщение в другой канал!")
        delete_message(message)
        custom_print("Удалили сообщение из словаря!")

    @nextcord.ui.button(label="× Отклонить", style=nextcord.ButtonStyle.danger)
    async def button_callback2(
        self, button: nextcord.ui.Button, interaction: nextcord.Interaction
    ):
        message = self.message
        user = await getUser(message.id)
        custom_print("Получили пользователя!")
        dm = await bot.create_dm(user)
        channel = bot.get_channel(1031936941651931176)
        custom_print("Создано лс человеку!")
        try:
            await dm.send(embed=declineEmbedGet(message.guild))
        except:
            await channel.send(content="<@{user.id}>", embed=declineEmbedGet(message.guild), delete_after=10)
        custom_print("Отправили сообщение в лс!")
        await interaction.response.pong()
        channel = bot.get_channel(Channel.ankettDeclinedId)
        custom_print("Получили канал отклоннённых заявок")
        new_content = (
            message.content
            + f"\n### × Заявка отклонена пользователем {interaction.user.name}"
        )
        newMessage = await channel.send(content=new_content, embeds=message.embeds)
        await interaction.response.send_message(
            f"Вы отклонили заявку: {newMessage.jump_url}", ephemeral=True
        )

        await message.delete()
        custom_print("Перенаправили сообщение в другой канал!")
        delete_message(message)
        custom_print("Удалили сообщение из словаря!")

class ProfileAnkettView(nextcord.ui.View):
    def __init__(self, message: nextcord.Message):
        super().__init__(timeout=None)
        self.message = message

    @nextcord.ui.button(label="✓ Принять", style=nextcord.ButtonStyle.green)
    async def button_callback1(
        self, button: nextcord.ui.Button, interaction: nextcord.Interaction
    ):
        message = self.message
        user = await getUser(message.id)
        custom_print("Получили пользователя!")
        dm = await bot.create_dm(user)
        channelChat = bot.get_channel(1031936941651931176)
        custom_print("Создано лс человеку!")
        try:
            await dm.send(embed=confirmEmbedGet(message.guild))
        except:
            await channelChat.send(content=f"<@{user.id}>", embed=confirmEmbedGet(message.guild), delete_after=10)
        custom_print("Отправили сообщение в лс!")
        await interaction.response.pong()
        channel = bot.get_channel(Channel.ankettConfirmedId)
        custom_print("Получили канал принятых заявок")
        new_content = (
            message.content
            + f"\n### ✓ Профиль принят пользователем {interaction.user.name}"
        )
        newMessage = await channel.send(content=new_content, embeds=message.embeds)
        await interaction.response.send_message(
            f"Вы приняли заявку: {newMessage.jump_url}", ephemeral=True
        )

        await message.delete()
        custom_print("Перенаправили сообщение в другой канал!")
        delete_message(message)
        custom_print("Удалили сообщение из словаря!")

    @nextcord.ui.button(label="× Отклонить", style=nextcord.ButtonStyle.danger)
    async def button_callback2(
        self, button: nextcord.ui.Button, interaction: nextcord.Interaction
    ):
        message = self.message
        user = await getUser(message.id)
        custom_print("Получили пользователя!")
        dm = await bot.create_dm(user)
        channel = bot.get_channel(1031936941651931176)
        custom_print("Создано лс человеку!")
        try:
            await dm.send(embed=declineEmbedGet(message.guild))
        except:
            await channel.send(content="<@{user.id}>", embed=declineEmbedGet(message.guild), delete_after=10)
        custom_print("Отправили сообщение в лс!")
        await interaction.response.pong()
        channel = bot.get_channel(Channel.ankettDeclinedId)
        custom_print("Получили канал отклоннённых заявок")
        new_content = (
            message.content
            + f"\n### × Профиль отклонена пользователем {interaction.user.name}"
        )
        newMessage = await channel.send(content=new_content, embeds=message.embeds)
        await interaction.response.send_message(
            f"Вы отклонили заявку: {newMessage.jump_url}", ephemeral=True
        )

        await message.delete()
        custom_print("Перенаправили сообщение в другой канал!")
        delete_message(message)
        custom_print("Удалили сообщение из словаря!")


class NextView(nextcord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @nextcord.ui.button(label="Далее", style=nextcord.ButtonStyle.green)
    async def button_callback1(
        self, button: nextcord.ui.Button, interaction: nextcord.Interaction
    ):
        await interaction.response.send_modal(modal=ankettModal2())
        self.stop()


# ==============#
# ----------------------------#
# ==============#


# =========#
# Embeds
# =========#
def confirmEmbedGet(guild: nextcord.Guild):
    confirmEmbed = Embed(
        title="Тех. Поддержка - Заявки",
        description="✓ Вы одобрены на проект!",
        color=nextcord.Color.green(),
    )
    confirmEmbed.set_thumbnail(guild.icon.url)
    return confirmEmbed


def declineEmbedGet(guild: nextcord.Guild):
    declineEmbed = Embed(
        title="Тех. Поддержка - Заявки",
        description="× К сожалению, вы не попали на проект.",
        color=nextcord.Color.red(),
    )
    declineEmbed.set_thumbnail(guild.icon.url)
    return declineEmbed


# ============#
# Окно Заявок
# ============#

usersData = {}


class ankettModal1(nextcord.ui.Modal):
    def __init__(self) -> None:
        super().__init__(title="Тех. поддержка - Заявка (1/2)")
        self.user_data = {}

        ankett = Anketa()
        tips = ankett.Tips()

        # ===| Имя
        self.NameInput = nextcord.ui.TextInput(
            label=ankett.name,
            style=nextcord.TextInputStyle.paragraph,
            placeholder=tips.name,
            required=True,
            max_length=1000,
            custom_id="name",
        )
        # ===| Возраст
        self.AgeInput = nextcord.ui.TextInput(
            label=ankett.age,
            style=nextcord.TextInputStyle.paragraph,
            placeholder=tips.age,
            required=True,
            max_length=1000,
            custom_id="ageinput",
        )
        # ===| О себе
        self.DescriptionInput = nextcord.ui.TextInput(
            label=ankett.description,
            style=nextcord.TextInputStyle.paragraph,
            placeholder=shorten_string(tips.description),
            required=True,
            min_length=50,
            max_length=1000,
            custom_id="about",
        )

        self.add_item(self.NameInput)
        self.add_item(self.AgeInput)
        self.add_item(self.DescriptionInput)

    async def callback(self, interaction: nextcord.Interaction):
        self.user_data = {
            "name": self.NameInput.value,
            "age": self.AgeInput.value,
            "description": self.DescriptionInput.value,
        }
        global usersData
        usersData[interaction.user.id] = self.user_data
        print(usersData)

        await interaction.response.send_message(
            "Нажмите Далее чтобы продолжить.", view=NextView(), ephemeral=True
        )


class ankettModal2(nextcord.ui.Modal):
    def __init__(self) -> None:
        super().__init__(title="Тех. поддержка - Заявка (2/2)")

        ankett = Anketa()
        tips = ankett.Tips()

        # ===| Лицензия или нет
        self.LicenseInput = nextcord.ui.TextInput(
            label=ankett.license,
            style=nextcord.TextInputStyle.short,
            placeholder=tips.license,
            required=True,
            max_length=20,
            custom_id="license",
        )
        # ===| Как нашёл?
        self.HowFindInput = nextcord.ui.TextInput(
            label=ankett.howFind,
            style=nextcord.TextInputStyle.short,
            placeholder=shorten_string(tips.howFind),
            required=True,
            max_length=80,
            custom_id="howfind",
        )
        # ===| Цели
        self.GoalsInput = nextcord.ui.TextInput(
            label=ankett.goals,
            style=nextcord.TextInputStyle.paragraph,
            placeholder=shorten_string(tips.goals),
            required=True,
            min_length=50,
            max_length=1000,
            custom_id="goals",
        )
        # ===| Никнейм в Майне
        self.NicknameInput = nextcord.ui.TextInput(
            label=ankett.nickname,
            style=nextcord.TextInputStyle.short,
            placeholder=tips.nickname,
            required=True,
            max_length=30,
            custom_id="nick",
        )

        self.add_item(self.LicenseInput)
        self.add_item(self.HowFindInput)
        self.add_item(self.GoalsInput)
        self.add_item(self.NicknameInput)

    async def callback(self, interaction: nextcord.Interaction):
        userId = interaction.user.id
        userName = interaction.user.name
        userAvatar = interaction.user.avatar.url if interaction.user.avatar else None
        userColor = (
            interaction.user.accent_color
            if interaction.user.accent_color
            else nextcord.Color.random()
        )
        global usersData
        user_data = usersData[interaction.user.id]
        del usersData[interaction.user.id]

        info = [
            user_data["name"],
            user_data["age"],
            user_data["description"],
            self.LicenseInput.value,
            self.HowFindInput.value,
            self.GoalsInput.value,
            self.NicknameInput.value,
        ]
        ankett = Anketa()
        allList = ankett.allList

        idOfChannel = Channel.ankettId
        titleString = f"Заявка пользователя {userName} (<@{userId}>)"

        channel = bot.get_channel(idOfChannel)
        embed = Embed(colour=userColor, title=titleString)
        embed.set_thumbnail(userAvatar)
        for i in range(len(info)):
            embed.add_field(name=allList[i], value=info[i])

        ankettMessage = await channel.send(
            content=f"Заявочка пользователя {interaction.user.display_name}",
            embed=embed,
        )
        await ankettMessage.edit(view=AnkettView(ankettMessage))

        messages = read_messages()
        message_id = ankettMessage.id
        messages[message_id] = interaction.user.id
        custom_print("изменяем сообщения")
        write_messages(messages)

        await interaction.response.send_message(
            "Заявка отправилась администраторам. \nОткройте ЛС, или напишите чего нибудь боту чтобы лс было открыто для бота - туда придёт ответ.",
            ephemeral=True,
        )

# ============#
# Окно ПРОФИЛЯ
# ============#

usersData = {}


class ProfileModal1(nextcord.ui.Modal):
    def __init__(self) -> None:
        super().__init__(title="Тех. поддержка - Профиль (1/2)")
        self.user_data = {}

        ankett = ProfileAnketa()
        tips = ankett.Tips()

        # ===| Имя
        self.NameInput = nextcord.ui.TextInput(
            label=ankett.name,
            style=nextcord.TextInputStyle.paragraph,
            placeholder=tips.name,
            required=True,
            max_length=1000,
            custom_id="name",
        )
        # ===| Возраст
        self.AgeInput = nextcord.ui.TextInput(
            label=ankett.age,
            style=nextcord.TextInputStyle.paragraph,
            placeholder=tips.age,
            required=True,
            max_length=1000,
            custom_id="ageinput",
        )
        # ===| О себе
        self.DescriptionInput = nextcord.ui.TextInput(
            label=ankett.description,
            style=nextcord.TextInputStyle.paragraph,
            placeholder=shorten_string(tips.description),
            required=True,
            min_length=50,
            max_length=1000,
            custom_id="about",
        )

        self.add_item(self.NameInput)
        self.add_item(self.AgeInput)
        self.add_item(self.DescriptionInput)

    async def callback(self, interaction: nextcord.Interaction):
        self.user_data = {
            "name": self.NameInput.value,
            "age": self.AgeInput.value,
            "description": self.DescriptionInput.value,
        }
        global usersData
        usersData[interaction.user.id] = self.user_data
        print(usersData)

        await interaction.response.send_message(
            "Нажмите Далее чтобы продолжить.", view=NextView(), ephemeral=True
        )


class ProfileModal2(nextcord.ui.Modal):
    def __init__(self) -> None:
        super().__init__(title="Тех. поддержка - Профиль (2/2)")

        ankett = Anketa()
        tips = ankett.Tips()

        # ===| Лицензия или нет
        self.LicenseInput = nextcord.ui.TextInput(
            label=ankett.license,
            style=nextcord.TextInputStyle.short,
            placeholder=tips.license,
            required=True,
            max_length=20,
            custom_id="license",
        )
        # ===| Как нашёл?
        self.HowFindInput = nextcord.ui.TextInput(
            label=ankett.howFind,
            style=nextcord.TextInputStyle.short,
            placeholder=shorten_string(tips.howFind),
            required=True,
            max_length=80,
            custom_id="howfind",
        )
        # ===| Цели
        self.GoalsInput = nextcord.ui.TextInput(
            label=ankett.goals,
            style=nextcord.TextInputStyle.paragraph,
            placeholder=shorten_string(tips.goals),
            required=True,
            min_length=50,
            max_length=1000,
            custom_id="goals",
        )
        # ===| Никнейм в Майне
        self.NicknameInput = nextcord.ui.TextInput(
            label=ankett.nickname,
            style=nextcord.TextInputStyle.short,
            placeholder=tips.nickname,
            required=True,
            max_length=30,
            custom_id="nick",
        )

        self.add_item(self.LicenseInput)
        self.add_item(self.HowFindInput)
        self.add_item(self.GoalsInput)
        self.add_item(self.NicknameInput)

    async def callback(self, interaction: nextcord.Interaction):
        userId = interaction.user.id
        userName = interaction.user.name
        userAvatar = interaction.user.avatar.url if interaction.user.avatar else None
        userColor = (
            interaction.user.accent_color
            if interaction.user.accent_color
            else nextcord.Color.random()
        )
        global usersData
        user_data = usersData[interaction.user.id]
        del usersData[interaction.user.id]

        info = [
            user_data["name"],
            user_data["age"],
            user_data["description"],
            self.LicenseInput.value,
            self.HowFindInput.value,
            self.GoalsInput.value,
            self.NicknameInput.value,
        ]
        ankett = ProfileAnketa()
        allList = ankett.allList

        idOfChannel = Channel.profileId
        titleString = f"Профиль пользователя {userName} (<@{userId}>)"

        channel = bot.get_channel(idOfChannel)
        embed = Embed(colour=userColor, title=titleString)
        embed.set_thumbnail(userAvatar)
        for i in range(len(info)):
            embed.add_field(name=allList[i], value=info[i])

        ankettMessage = await channel.send(
            content=f"Профиль пользователя {interaction.user.display_name}",
            embed=embed,
        )
        await ankettMessage.edit(view=AnkettView(ankettMessage))

        messages = read_messages()
        message_id = ankettMessage.id
        messages[message_id] = interaction.user.id
        custom_print("изменяем сообщения")
        write_messages(messages)

        await interaction.response.send_message(
            "Профиль отправился администраторам. \nОткройте ЛС, или напишите чего нибудь боту чтобы лс было открыто для бота - туда придёт ответ.",
            ephemeral=True,
        )


@bot.slash_command(name="fix_view", description="Пофиксить заявку (Dev mode ON)")
async def fix_view(ctx: nextcord.Interaction, message_id: str, user: nextcord.User):
    channel = bot.get_channel(Channel().ankettId)
    message = await channel.fetch_message(int(message_id))
    view = AnkettView(message)
    await message.edit(view=view)
    messages = read_messages()
    message_id = int(message.id)
    if not message_id in messages:
        messages[message_id] = user.id
    custom_print("изменяем сообщения")
    custom_print(messages)
    write_messages(messages)
    await ctx.response.send_message("Заявка пофикшена! (вроде бы)", ephemeral=True)


@bot.slash_command(name="get_dict", description="Получить словарь")
async def get_dict(ctx: nextcord.Interaction):
    await ctx.response.send_message(f"{read_messages()}", ephemeral=True)


@bot.slash_command(name="clean_dict", description="Очистить словарь")
async def clear_dict(ctx: nextcord.Interaction):
    custom_print("очистка словаря при помощи /clean_dict")
    write_messages({})
    await ctx.response.send_message("ok!", ephemeral=True)


my_secret = os.environ["TOKEN"]
bot.run(my_secret)