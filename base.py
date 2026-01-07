import telebot

API_TOKEN = '7710490143:AAH9sqKv2JSOqX-sL9sxHtv-BYoLLyPh0zM'
ADMIN_IDS = [1801023782, 1234567890]  # Добавь нужных админов

bot = telebot.TeleBot(API_TOKEN)

# Временное хранилище данных пользователей
user_data = {}

@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id
    user_data[user_id] = {'photos': [], 'state': 'awaiting_photos'}
    
    bot.reply_to(
        message,
        "Привет! Отправь мне одно или несколько фото.\n"
        "Когда закончишь, отправь команду /done\n"
        "Чтобы отменить отправку - /cancel"
    )

@bot.message_handler(commands=['cancel'])
def handle_cancel(message):
    user_id = message.from_user.id
    if user_id in user_data:
        del user_data[user_id]
        bot.reply_to(message, "Отправка отменена. Все фото удалены.")
    else:
        bot.reply_to(message, "У вас нет активных сессий отправки.")

@bot.message_handler(commands=['done'])
def handle_done(message):
    user_id = message.from_user.id
    if user_id not in user_data or not user_data[user_id]['photos']:
        bot.reply_to(message, "Сначала отправьте хотя бы одно фото.")
        return
        
    user_data[user_id]['state'] = 'awaiting_caption'
    bot.reply_to(
        message,
        "Отлично! Теперь напиши описание для всех фото.\n"
        "Если не хочешь добавлять описание - напиши *пусто*.",
        parse_mode="Markdown"
    )

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    user_id = message.from_user.id
    
    # Если пользователь новый или не в режиме отправки фото
    if user_id not in user_data:
        user_data[user_id] = {'photos': [], 'state': 'awaiting_photos'}
    
    # Проверяем состояние
    if user_data[user_id]['state'] != 'awaiting_photos':
        bot.reply_to(message, "Сначала заверши предыдущее действие!")
        return
        
    # Сохраняем фото
    photo = message.photo[-1].file_id
    user_data[user_id]['photos'].append(photo)
    user_data[user_id]['user'] = message.from_user
    
    count = len(user_data[user_id]['photos'])
    bot.reply_to(
        message,
        f"Фото #{count} сохранено!\n"
        "Отправь еще фото или нажми /done чтобы закончить."
    )

@bot.message_handler(func=lambda message: 
    message.from_user.id in user_data and 
    user_data[message.from_user.id]['state'] == 'awaiting_caption')
def handle_caption(message):
    user_id = message.from_user.id
    data = user_data[user_id]
    photos = data['photos']
    user = data['user']
    text = message.text.strip()

    if text.lower() == "пусто":
        caption = f"📸 Фото от @{user.username or user.first_name} (ID: {user.id})"
    else:
        caption = f"📸 Фото от @{user.username or user.first_name} (ID: {user.id})\n{text}"

    # Отправляем все фото администраторам
    for admin_id in ADMIN_IDS:
        # Если фото несколько - отправляем как альбом
        if len(photos) > 1:
            media_group = [telebot.types.InputMediaPhoto(photo) for photo in photos]
            media_group[0].caption = caption  # Добавляем описание только к первому фото
            bot.send_media_group(admin_id, media_group)
        else:
            bot.send_photo(admin_id, photos[0], caption=caption)

    # Очищаем данные пользователя
    del user_data[user_id]
    bot.send_message(user_id, f"Все фото ({len(photos)} шт.) отправлены администраторам!")

@bot.message_handler(func=lambda message: True)
def handle_other_messages(message):
    user_id = message.from_user.id
    if user_id in user_data:
        state = user_data[user_id]['state']
        if state == 'awaiting_photos':
            bot.reply_to(
                message, 
                "Я жду от тебя фото или команду /done.\n"
                "Если хочешь отменить отправку - /cancel"
            )
        elif state == 'awaiting_caption':
            bot.reply_to(message, "Пожалуйста, отправь описание для фото или 'пусто'")
    else:
        bot.reply_to(
            message, 
            "Отправь /start чтобы начать отправку фото"
        )

if name == 'main':
    print("Бот запущен...")
    bot.infinity_polling()