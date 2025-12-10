import telebot
import random
from telebot import types

# =================================================================
# === НАСТРОЙКИ ===
# =================================================================

# 1. ВСТАВЬТЕ СЮДА ВАШ ТОКЕН БОТА, полученный от @BotFather
BOT_TOKEN = 'ВАШ_ТОКЕН_БОТА_ЗДЕСЬ' 

# 2. ВСТАВЬТЕ СЮДА ВАШ ID (Организатора). 
# Только этот пользователь сможет запустить команду /draw.
# Ваш ID можно узнать у бота @userinfobot.
ORGANIZER_ID = 123456789  # <--- ЗАМЕНИТЕ ЭТО ЧИСЛО НА ВАШ ID
MIN_PARTICIPANTS = 3     # Минимальное количество участников для жеребьевки

# =================================================================
# === ИНИЦИАЛИЗАЦИЯ ===
# =================================================================

bot = telebot.TeleBot(BOT_TOKEN)

# Словарь для хранения информации об участниках: 
# {ID_пользователя: {'name': 'Имя', 'receiver': 'Имя_получателя'}}
participants = {} 
# Флаг, чтобы знать, запущен ли процесс жеребьевки
drawing_done = False


# =================================================================
# === КОМАНДЫ БОТА ===
# =================================================================

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    """Отправляет приветственное сообщение и объясняет правила."""
    welcome_text = (
        "🎅 **Добро пожаловать в Тайный Санта Бот!**\n"
        "-------------------------------------\n\n"
        "**Инструкции:**\n"
        "1. **Регистрация:** Напишите **`/register Ваше Имя`** (например, `/register Иван Петров`).\n"
        "2. **Проверка:** Посмотрите список участников: `/list`.\n"
        "3. **Жеребьевка (Только для Организатора):** Когда все готовы, нажмите **`/draw`**.\n"
        "4. **Узнать пару:** После жеребьевки нажмите **`/whoismine`**, чтобы узнать имя вашего получателя.\n"
    )
    bot.reply_to(message, welcome_text, parse_mode='Markdown')

@bot.message_handler(commands=['register'])
def register(message):
    """Регистрация участника."""
    user_id = message.from_user.id

    if drawing_done:
        bot.reply_to(message, "⚠️ Жеребьевка уже проведена! Регистрация закрыта.")
        return

    # Извлекаем имя из сообщения
    try:
        # Убираем /register и все пробелы в начале/конце
        name = message.text.split(maxsplit=1)[1].strip()
    except IndexError:
        bot.reply_to(message, "❌ Пожалуйста, укажите ваше имя после команды. Пример: `/register Анна Смирнова`")
        return

    if not name:
        bot.reply_to(message, "❌ Имя не может быть пустым.")
        return

    if user_id in participants:
        old_name = participants[user_id]['name']
        participants[user_id]['name'] = name
        bot.reply_to(message, f"✅ Вы успешно **обновили** ваше имя с **{old_name}** на **{name}**.")
    else:
        participants[user_id] = {'name': name, 'receiver': None}
        bot.reply_to(message, f"🎉 Вы успешно зарегистрированы как **{name}**! Ждите начала жеребьевки.", parse_mode='Markdown')
        
    print(f"[LOG] Участник зарегистрирован/обновлен: ID {user_id}, Имя: {name}")


@bot.message_handler(commands=['list'])
def list_participants(message):
    """Показывает список всех зарегистрированных участников."""
    if not participants:
        bot.reply_to(message, "Список участников пока пуст.")
        return

    list_text = "📝 **Зарегистрировано участников:** {count}\n\n".format(count=len(participants))
    for data in participants.values():
        list_text += f"* {data['name']}\n"
        
    bot.reply_to(message, list_text, parse_mode='Markdown')
    
    
@bot.message_handler(commands=['draw'])
def draw_pairs(message):
    """Проводит жеребьевку и рассылает результаты."""
    global drawing_done
    
    # --- БЛОК ПРОВЕРКИ ДОСТУПА ---
    if message.from_user.id != ORGANIZER_ID:
        # Проверяем, совпадает ли ID пользователя с ID организатора
        bot.reply_to(message, "🛑 **Доступ запрещен.** Только организатор может проводить жеребьевку.")
        return 

    if drawing_done:
        bot.reply_to(message, "⚠️ Жеребьевка **уже проведена**. Повторный запуск невозможен.")
        return
        
    if len(participants) < MIN_PARTICIPANTS:
        bot.reply_to(message, f"❌ Для жеребьевки нужно минимум {MIN_PARTICIPANTS} участника. Сейчас: {len(participants)}.")
        return

    # ---------------------------------
    # --- 1. ПОДГОТОВКА И ЖЕРЕБЬЕВКА ---
    # ---------------------------------
    
    participants_ids = list(participants.keys())
    receivers_ids = participants_ids[:] # Копия списка ID для получателей
    
    # Цикл, пока не получим корректное распределение (даритель != получателю)
    is_valid_draw = False
    while not is_valid_draw:
        random.shuffle(receivers_ids)
        is_valid_draw = True
        for i in range(len(participants_ids)):
            if participants_ids[i] == receivers_ids[i]:
                is_valid_draw = False
                break
                
    # -------------------------------------------
    # --- 2. ФОРМИРОВАНИЕ ПАР И РАССЫЛКА ---
    # -------------------------------------------
    
    drawing_done = True
    bot.reply_to(message, "🔮 **Жеребьевка проведена!**\nРезультаты рассылаются участникам. Пожалуйста, подождите...")
    
    print("[LOG] Жеребьевка завершена. Результаты:")
    
    successful_sends = 0
    
    # Рассылка: каждому дарителю сообщаем имя его получателя
    for i in range(len(participants_ids)):
        giver_id = participants_ids[i]
        receiver_id = receivers_ids[i]
        
        giver_name = participants[giver_id]['name']
        receiver_name = participants[receiver_id]['name']
        
        # Сохраняем имя получателя в данных дарителя для команды /whoismine
        participants[giver_id]['receiver'] = receiver_name 
        
        try:
            bot.send_message(
                giver_id, 
                f"🎁 **ПОЗДРАВЛЯЕМ, {giver_name.upper()}!**\n\n"
                f"Ваш тайный получатель подарка — **{receiver_name}**!\n\n"
                "Секрет раскрыт! Начинайте выбирать подарок!\n"
                "Используйте команду `/whoismine`, если забудете."
                , parse_mode='Markdown'
            )
            print(f"  {giver_name} -> {receiver_name}")
            successful_sends += 1
        except Exception as e:
            print(f"  [ERROR] Не удалось отправить сообщение {giver_name} (ID {giver_id}): {e}")
            
    bot.send_message(message.chat.id, 
                     f"✅ **Рассылка завершена.** Успешно отправлено {successful_sends} из {len(participants)} сообщений.")


@bot.message_handler(commands=['whoismine'])
def who_is_mine(message):
    """Показывает имя получателя текущему пользователю."""
    user_id = message.from_user.id
    
    if not drawing_done:
        bot.reply_to(message, "❌ Жеребьевка еще не проведена. Дождитесь, пока организатор нажмет `/draw`.")
        return
        
    if user_id not in participants:
        bot.reply_to(message, "❌ Вы не зарегистрированы. Пожалуйста, сначала зарегистрируйтесь, используя `/register Ваше Имя`.")
        return
        
    receiver_name = participants[user_id].get('receiver') 
    
    if receiver_name:
        bot.reply_to(message, 
                     f"🎁 **Ваш тайный получатель:**\n\n**{receiver_name}**\n\nСчастливого Тайного Санты!", 
                     parse_mode='Markdown')
    else:
         bot.reply_to(message, 
                     "⚠️ Ваш получатель еще не был назначен. Дождитесь завершения жеребьевки.")

# =================================================================
# === ЗАПУСК БОТА ===
# =================================================================

if __name__ == '__main__':
    if BOT_TOKEN == 'ВАШ_ТОКЕН_БОТА_ЗДЕСЬ' or ORGANIZER_ID == 123456789:
        print("❌ ОШИБКА: Пожалуйста, замените BOT_TOKEN и ORGANIZER_ID в коде перед запуском!")
    else:
        print("🤖 Бот Тайный Санта запущен и готов к работе...")
        # Используем infinity_polling для непрерывной работы
        bot.infinity_polling()

