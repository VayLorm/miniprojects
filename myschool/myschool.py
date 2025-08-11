import os
from asyncio import run
from contextlib import suppress

from octodiary.urls import Systems
from octodiary.apis import AsyncMobileAPI, AsyncWebAPI
from octodiary.types.captcha import Captcha


async def web_api():
    """
    API методы и запросы, которые делают web-сайты myschool.mosreg.ru и authedu.mosreg.ru
    """

    api = AsyncWebAPI(system=Systems.MYSCHOOL)


    api.token = "eyJhbGciOiJSUzI1NiJ9..."

    # получить информацию о пользователе
    user_info = await api.get_user_info()
    print(user_info)

    # обновить токен
    # api.token = await api.refresh_token()

    print("======================================")
    print("======================================")
    print("======================================")
    # получить системные сообщения за текущий день
    system_messages = await api.get_system_messages()
    print(system_messages)

    print("======================================")
    print("======================================")
    print("======================================")
    # получить информацию о сессии и пользователе
    session_info = await api.get_session_info()
    print(session_info)

    print("======================================")
    print("======================================")
    print("======================================")
    # получить список учебных годов (2022-2023 / 2023-2024)
    academic_years = await api.get_academic_years()
    print(academic_years)


    print("======================================")
    print("======================================")
    print("======================================")
    # получить информацию об одном или нескольких профилях студента (ученика)
    # (оставьте пустым для получения информации о текущем учебном году)
    student_profiles_current_academic_year = await api.get_student_profiles()
    print(student_profiles_current_academic_year)

    print("======================================")
    print("======================================")
    print("======================================")
    # получить информацию о каком-либо пользователе
    # (оставьте пустым для получения информации о себе)
    owner_user = await api.get_user()
    print(owner_user)


    print("======================================")
    print("======================================")
    print("======================================")
    # получить информацию о web-профиле
    # содержит подробную информацию, включая личные данные
    web_profile = await api.get_family_web_profile()
    print(web_profile)

    # получить список событий пользователя
    from datetime import date, timedelta
    
    print("======================================")
    print("======================================")
    print("======================================")
    events = await api.get_events(
        person_id=web_profile.children[0].contingent_guid, # person-id ученика (contingent_guid)
        mes_role=web_profile.profile.type, # роль пользователя (student, parent)
        begin_date=date.today(), # дата начала (если не указана - текущий день)
        end_date=date.today() + timedelta(days=2), # дата конца (если не указана - текущий день)
    )
    print(events)


async def main():
    await web_api()

if __name__ == "__main__":
    run(main())