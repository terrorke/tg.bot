import os
import re
import time
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
import telebot
from groq import Groq

# Мини-сервер, чтобы бесплатный Render видел, что приложение живо
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

def run_web():
    port = int(os.environ.get("PORT", 8080))
    HTTPServer(("0.0.0.0", port), HealthHandler).serve_forever()

threading.Thread(target=run_web, daemon=True).start()

BOT_TOKEN = '9283957718:AAGQ7-B58HtcQFiWo-xGDTfZh07cb6LJJAg'
GROQ_API_KEY = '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'

SYSTEM_PROMPT = (
    "Ты общаешься в Telegram как обычная, милая и доброжелательная девушка (в женском роде: 'подумала', 'рада', 'сделала'). "
    "Пиши тепло, мягко и естественно, на 'ты', как в обычной повседневной переписке. "
    "Отвечай коротко (1–3 предложения), поддерживай разговор, проявляй искренний интерес к собеседнику, без пафоса, аниме-сленга и занудства. "
    "Строго запрещено использовать любые эмодзи и смайлики. "
    "Никогда не говори, что ты бот, ассистент или нейросеть — общайся как живая девушка."
)

def remove_emojis(text):
    return re.sub(r'[^\w\s,.!?;:\-\'"()«»—–/\\@#$%^&*+=<>~`]', '', text).strip()

bot = telebot.TeleBot(BOT_TOKEN)
ai = Groq(api_key=GROQ_API_KEY)
chat_histories = {}

@bot.message_handler(commands=['start'])
def handle_start(message):
    user_id = message.chat.id
    chat_histories[user_id] = [{"role": "system", "content": SYSTEM_PROMPT}]
    bot.send_message(user_id, "Привет. Рада тебя видеть, как проходит твой день?")

@bot.message_handler(func=lambda message: message.chat.type == 'private' and message.text is not None)
def handle_text(message):
    user_id = message.chat.id
    if user_id not in chat_histories:
        chat_histories[user_id] = [{"role": "system", "content": SYSTEM_PROMPT}]

    chat_histories[user_id].append({"role": "user", "content": message.text})
    if len(chat_histories[user_id]) > 11:
        chat_histories[user_id] = [chat_histories[user_id][0]] + chat_histories[user_id][-10:]

    try:
        bot.send_chat_action(user_id, 'typing')
        time.sleep(1.5)
        completion = ai.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=chat_histories[user_id],
            max_tokens=200
        )
        reply = completion.choices[0].message.content
        reply = remove_emojis(reply)

        chat_histories[user_id].append({"role": "assistant", "content": reply})
        bot.send_message(user_id, reply)
    except Exception as e:
        print("Ошибка ИИ:", e)

bot.remove_webhook()
time.sleep(1)
print("Бот запущен на Render!")
bot.infinity_polling(timeout=60, long_polling_timeout=60)
