from datetime import datetime, timedelta
from tokens import API_TOKEN, ID_INSTANCE
import requests
import time
import pandas as pd
import os
import re
import json

API_URL = "https://api.green-api.com"
API_TOKEN = API_TOKEN
ID_INSTANCE = ID_INSTANCE

folder_path = 'users'

class WhatsAppBot:
    """
        Класс WhatsApp бота для работы с входящими заявками
    """
    def __init__(self):
        pass

    def jsconverter(self, jsname):
        """
            Метод для создания и отправки правильного js файла

            Args:
                jsname (str): имя преподготовочного js файла для пересоздания его в правильный
            Returns:
                Возвращает созданный json файл с заполненными данными
        """
        file_path = f"users/JS4send/{jsname}" #ТУТ ПРИДУМАТЬ ПЕРЕСОЗДАНИЕ ФАЙЛА
        with open(f"users/{jsname}", 'r', encoding='utf-8') as f:
            original_data = json.load(f)
        transformed_data = {
    "Command": "WhatsAppINC",
    "Source": {
        "Type": "WhatsApp",
        "Instance": original_data["chat_id"],
        "ThreadID": original_data["start_time"],
    },
    "Dest": {
        "Type": "OTRS",
        "Instance": "otrs6-dev.iris-retail.ru",
        "AZSinfo": original_data["azs"],
        "WhatsAppUserInfo": {
            "Username": original_data["name"],
            "Chat_id": original_data["chat_id"],
            "UserContact": original_data["contact"],
        },
        "MessageID": original_data["message_id"]
    },
    "Files": original_data["attachments"],
    "Body": f"<p><b>Заявка WhatsApp</b></p><ul><li>Проблема: {original_data['problem_message']}</li><li>Рабочее место: {original_data['workplace']}</li><li>Номер телефона инициатора: {original_data['phone_number']}</li><li>Имя в WhatsApp: {original_data['name']}</li><li>Номера связанных заявок: {original_data['otrs7']}, {original_data['otrs9']}</li></ul>",
    "Subject": "Заявка WhatsApp",
    "_Queue": {
        "Submitted": original_data["end_time"]
        }
    }
        with open(f"{file_path}", '+w', encoding='utf-8') as f:
            json.dump(transformed_data, f, ensure_ascii=False, indent=2)

    def set_reaction(self, chat_id, message_id, reaction):
        url = f'https://api.green-api.com/waInstance{ID_INSTANCE}/sendMessage/{API_TOKEN}'
        payload = {
            "chatId": f"{chat_id}",
            "message": f"{reaction}",
            "quotedMessageId": f'{message_id}'
        }
        response = requests.post(url, json=payload)
        print(response.json())  # Ответ от сервера Green API

    def message_handler(self, name, sender_number, chat_id, message=None, message_id=None, attachments=[]):
        """
        Метод для фильтрации каждого полученного сообщения

        Args:
            name (str): Имя пользователя
            sender_number (str): Номер телефона пользователя
            chat_id (str): Айди чата в котором было получено сообщение
            message (str): Текст сообщения
            message_id (str): Идентификационный номер сообщения
            attachments (list): Прикрепленные вложения
        Returns:
            Возвращает созданный json файл с заполненными данными
        """
        if message != None:
            def filewritter(userdict):
                """Метод выполняет функцию создания или заполнения уже созданного преподготововчного json файла"""
                file_path = f'users/{chat_id}-{name}'

                if not os.path.exists(f"{file_path}.json"):
                    with open(f"{file_path}.json", "w", encoding="utf-8") as jsfile:
                        json.dump(userdict, jsfile, indent=4, ensure_ascii=False)
                else:
                    with open(f"{file_path}.json", 'r', encoding='utf-8') as readinfo:
                        content = json.load(readinfo)
                    if userdict['azs'] != content['azs'] and userdict['azs'] != None and content['azs'] != None:
                        with open(f"{file_path}.json", 'r', encoding='utf-8') as readinfo:
                            content = json.load(readinfo)
                        print(f'Другая азс, ваша заявка: {content}') # тут обработчик отправки

                        react = f'Введена другая АЗС, заявка с азс номер: {content['azs']} принято в работу ✅'
                        message_id = content['message_id']
                        self.set_reaction(chat_id, message_id, react)

                        self.jsconverter(f"{chat_id}-{name}")
                        os.remove(f"{file_path}.json")
                        message_state(message)
                    else:
                        if content['azs'] == None:
                            content['azs'] = azs_finder(message)
                        if content['name'] == "":
                            content['name'] = 'Андрей'
                        if content['phone_number'] == None:
                            content['phone_number'] = phone_number(message)
                        if content['workplace'] == None:
                            content['workplace'] = workplace_number(message)
                        else:
                            if workplace_number(message) != None:
                                content['workplace'] += f',{workplace_number(message)}'
                            else:
                                pass
                        if content['otrs7'] == None:
                            content['otrs7'] = seven_digit_otrs(message)
                        if content['otrs9'] == None:
                            content['otrs9'] = nine_digit_otrs(message)
                        if content['message_id'] == '':
                            content['message_id'] = userdict['message_id']
                        if content['problem_message'] == None:
                            content['problem_message'] = problem_message(message)
                        else:
                            if content['problem_message'] != None and userdict['problem_message'] != None:
                                content['problem_message'] += f',{problem_message(message)}'
                        with open(f"{file_path}.json", "w", encoding="utf-8") as jsfile:
                            json.dump(content, jsfile, indent=4, ensure_ascii=False)

            def message_state(message):
                """Выполняет создание поступаемого сообщения через словарь, а также проверяет его состояние по времени"""
                time_start = datetime.now()
                time_end = time_start + timedelta(minutes=1)

                info_dict = {}
                info_dict['name'] = name
                info_dict['chat_id'] = chat_id
                info_dict['azs'] = azs_finder(message)
                info_dict['contact'] = f'{name}: {sender_number}'
                info_dict['problem_message'] = problem_message(message)
                info_dict['phone_number'] = phone_number(message)
                info_dict['workplace'] = workplace_number(message) #Тоже сделать
                info_dict['otrs7'] = seven_digit_otrs(message)
                info_dict['otrs9'] = nine_digit_otrs(message)
                info_dict['message_id'] = message_id
                info_dict['start_time'] = time_start.isoformat()
                info_dict['end_time'] = time_end.isoformat()
                info_dict['attachments'] = attachments
                filewritter(info_dict)

            def azs_finder(message):
                """Находит 5-и значный номер в сообщении и проверяет его на соответствие номера АЗС"""
                azs_list = (pd.read_excel('AZS-hosts.xlsx'))['AZS'].tolist()
                if re.search(r'\b\d{5}\b', message):
                    azsfinder = re.search(r'\b\d{5}\b', message).group()
                    if azsfinder:
                        azs = int(azsfinder)
                        if azs in azs_list:
                            return azs

            def seven_digit_otrs(message):
                """Находит 7-и значный номер в сообщении и проверяет его на соответствие номера заявки в ОТРС"""
                if re.search(r'\b\d{7}\b', message):
                    seven_digit_number = re.search(r'\b\d{7}\b', message).group()
                    return seven_digit_number

            def nine_digit_otrs(message):
                """Находит 9-и значный номер в сообщении и проверяет его на соответствие номера заявки в ОТРС"""
                if re.search(r'\b\d{9}\b', message):
                    nine_digit_number = re.search(r'\b\d{9}\b', message).group()
                    return nine_digit_number


            def phone_number(message):
                """Находит номер телефона в сообщении"""
                if re.search(r'\b[\+]?[78]\d{10}\b', message):
                    phone = re.search(r'\b[\+]?[78]\d{10}\b', message).group()
                    return phone

            def workplace_number(message):
                """Находит описание рабочего места в сообщении с помощью регулярных выражений"""
                pattern = r'(?:\b(?:касса|киоск|апт|pos|пос|kso|ксо)\b\s*(?:номер\s*)?(?:один|два|три|четыре|пять|шесть|семь|восемь|девять|десять|\d))|' \
                          r'(?:\b(?:касса|киоск|апт|pos|пос|kso|ксо)\b\s*№?\s*\d)|' \
                          r'(?:\b(?:первый|первая|второй|вторая|третий|третья|четвёртый|четвёртая|пятый|пятая|шестой|шестая|седьмой|седьмая|восьмой|восьмая|девятый|девятая|десятый|десятая)\s*(?:касса|киоск|апт|pos|пос|kso|ксо)\b)|' \
                          r'(?:\b(?:касса|киоск|апт|pos|пос|kso|ксо)\d*\b)|' \
                          r'(?:\b\d\s*(?:касса|киоск|апт|pos|пос|kso|ксо)\b)'
                workplace_match = re.findall(pattern, message, flags=re.IGNORECASE)
                return ''.join(workplace_match) if workplace_match else None

            def problem_message(message):
                """Находит возможную проблему в сообщении"""
                # Список ключевых слов для поиска
                keywords = [
                    'сломалось',
                    'не работает',
                    'не функционирует',
                    'сломался',
                    'выключен',
                    'сломалась',
                    'выключена',
                    'остановка'
                ]
                pattern = re.compile('|'.join(map(re.escape, keywords)), flags=re.IGNORECASE)
                if pattern.search(message):
                    return message

            message_state(message)
            azs_finder(message)
            seven_digit_otrs(message)
            nine_digit_otrs(message)
            phone_number(message)
            workplace_number(message)
            problem_message(message)
        else:
            pass

    def photo_add(self, photo_name, photo_chat_id, photo_date, sender_number):
            """
                Добавляет в файл json путь к добавленной фотографии в список attachments

                Args:
                    photo_name (str): Имя пользователя
                    sender_number (str): Номер телефона пользователя
                    photo_chat_id (str): Айди чата в котором было получено сообщение
                    photo_date (str): Дата фотографии

                Returns:
                    Добавляет путь к фотографии в json файл или создает новый
            """
            file_path = f'users/{photo_chat_id}-{photo_name}.json'
            if os.path.exists(file_path):
                try:
                    with open(f"{file_path}", 'r', encoding='utf-8') as readinfo:
                        content = json.load(readinfo)
                        attachments = content['attachments']
                        full_name = f'photo{photo_chat_id}_{photo_name}{photo_date}'
                        if full_name not in attachments:
                            photo_info = (f'''{{
                            "Name": "{full_name}",
                            "Path": "users/attachments/{full_name}"
                            }}''')
                            photo_info = json.loads(photo_info)
                            attachments.append(photo_info)
                            print(f'photos{attachments}')
                        with open(f'{file_path}', 'w', encoding='utf-8') as file:
                            json.dump(content, file, ensure_ascii=False, indent=4)
                except Exception as e:
                    print(e)
            else:
                full_name = f'photo{photo_chat_id}_{photo_name}{photo_date}'
                photo_info = (f'''{{
                                          "Name": "{full_name}",
                                          "Path": "users/attachments/{full_name}"
                                          }}''')
                photo_info = json.loads(photo_info)
                attachments = ([photo_info])
                time_start = datetime.now()
                time_end = time_start + timedelta(minutes=1)

                info_dict = {}
                info_dict['name'] = photo_name
                info_dict['chat_id'] = photo_chat_id
                info_dict['azs'] = None
                info_dict['contact'] = f'{photo_name}: {sender_number}'
                info_dict['problem_message'] = None
                info_dict['phone_number'] = None
                info_dict['workplace'] = None
                info_dict['otrs7'] = None
                info_dict['otrs9'] = None

                info_dict['start_time'] = time_start.isoformat()
                info_dict['end_time'] = time_end.isoformat()
                info_dict['attachments'] = attachments
                info_dict['message_id'] = ''

                try:
                    with open(f"{file_path}", 'w', encoding='utf-8') as writter:
                        json.dump(info_dict, writter, ensure_ascii=False, indent=4)
                except Exception as e:
                    print(e)


    def timecheck(self):
        """Проверка на истечение времени сообщения"""
        timenow = datetime.now()
        #print(timenow)
        for filename in os.listdir(folder_path):
            if filename.endswith('.json'):
                file_path = os.path.join(folder_path, filename)
                with open(file_path, 'r', encoding='utf-8') as file:
                    content = json.load(file)
                    endtime = datetime.fromisoformat(content['end_time'])
                if timenow >= endtime:
                    chat_id = content['chat_id']
                    print(f'Время истекло, файл {content} отправлен')  # тут обработчик отправки
                    message_id = content['message_id']
                    reaction = 'Время истекло, заявка со всеми данными отправлена в обработку ✅'
                    self.set_reaction(chat_id, message_id, reaction)
                    print(file_path)
                    print(filename)
                    self.jsconverter(filename)
                    os.remove(f"{file_path}")

    def download_message(self, url_image, chat_id, name='Андрей', sender_number=None):
        """
            Загружает входящую фотографию по пути - users/attachments, а также переименовывает ее

            Args:
                url_image (str): url ссылка фотографии
                chat_id (str): Айди чата
                name (str): Имя входящей фотографии
                sender_number (str): Номер телефона отправителя
            Returns:
            Качает и сохраняет фото по необходимому пути
        """
        photo_date = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        save_path = f"users/attachments/photo{chat_id}_{name}{photo_date}.jpg"
        response = requests.get(url_image, stream=True)
        if response.status_code == 200:
            with open(save_path, "wb") as f:
                for chunk in response.iter_content(1024):
                    f.write(chunk)

        self.photo_add(name, chat_id, photo_date, sender_number)

    def check_messages(self):
        """Получаем новые сообщения из входящей очереди"""
        response = requests.get(
            f"{API_URL}/waInstance{ID_INSTANCE}/ReceiveNotification/{API_TOKEN}"
        )
        if response.status_code == 200 and response.json():
            message_data = response.json()
            receipt_id = message_data["receiptId"]
            message_body = message_data["body"]
            """Проверяем, что это текстовое сообщение"""
            if message_body["messageData"]["typeMessage"] == "textMessage":
                chat_id = message_body["senderData"]["chatId"]
                message_text = message_body["messageData"]["textMessageData"]["textMessage"]
                name = message_body["senderData"]["sender"]
                print(name)
                sender_number = message_body["senderData"]["sender"]
                message_id = message_body['idMessage']
                print(f"Получено сообщение: {message_text} от {chat_id}, Контакт отправителя: {name} - {sender_number}")

                self.message_handler(name, chat_id, sender_number, message_text, message_id)

            elif message_body["messageData"]["typeMessage"] == "imageMessage":
                name = message_body["senderData"]["sender"]
                print(name)
                chat_id = message_body["senderData"]["chatId"]
                url_image = message_body["messageData"]["fileMessageData"]["downloadUrl"]
                sender_number = message_body["senderData"]["sender"]

                self.download_message(url_image, chat_id, name, sender_number)
            # Удаляем уведомление после обработки
            requests.delete(
                f"{API_URL}/waInstance{ID_INSTANCE}/DeleteNotification/{API_TOKEN}/{receipt_id}"
            )

    def run(self):
        """Запускает бота в бесконечном цикле"""
        print("Бот запущен и работает...")
        while True:
            self.check_messages()
            self.timecheck()
            time.sleep(1)


# Запуск бота
if __name__ == "__main__":
    bot = WhatsAppBot()
    bot.run()
