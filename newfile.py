import asyncio
import os
import requests
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, CommandStart
from google import genai

# ================= НАСТРОЙКА КЛЮЧЕЙ =================
BOT_TOKEN = "8562052764:AAFEWBy4qxG7k8jGJ8bjXQpNuM7taZuq3UE"
GEMINI_KEY = "AQ.Ab8RN6LafaPzOxcN_dyTMdHgls4gvxL38ifEnvMo2TMrUWbkyA"
# Опционально: если есть ключ Groq, вставь сюда (начинается на gsk_...)
GROQ_KEY = "ВСТАВЬ_СЮДА_КЛЮЧ_GROQ_ЕСЛИ_ЕСТЬ" 

# Инициализация ИИ клиентов
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
try:
    gemini_client = genai.Client(api_key=GEMINI_KEY)
except Exception as e:
    print(f"Ошибка инициализации Gemini: {e}")
    gemini_client = None

# ================= ФУНКЦИИ ИИ =================

# 1. Общение через Gemini (Работает по умолчанию)
def ask_gemini(text):
    if not gemini_client:
        return "Ошибка: Клиент Gemini не настроен."
    try:
        response = gemini_client.models.generate_content(
            model="gemini-2.5-flash", # Возвращаем стабильную рабочую версию для текста
            contents=text
        )
        return response.text
    except Exception as e:
        return f"Ошибка Gemini: {str(e)}"

# 2. Общение через Groq (Быстрая Llama-3)
def ask_groq(text):
    if not GROQ_KEY or "ВСТАВЬ" in GROQ_KEY:
        return "Ключ Groq не указан. Используйте текстовый чат (работает через Gemini)."
    try:
        url = "https://groq.com"
        headers = {
            "Authorization": f"Bearer {GROQ_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "llama3-8b-8192",
            "messages": [{"role": "user", "content": text}]
        }
        res = requests.post(url, json=data, headers=headers, timeout=10)
        if res.status_code == 200:
            return res.json()["choices"][0]["message"]["content"]
        return f"Ошибка Groq (Код {res.status_code})"
    except Exception as e:
        return f"Ошибка подключения к Groq: {str(e)}"

# ================= ХЕНДЛЕРЫ БОТА =================

@dp.message(CommandStart())
async def start_cmd(message: types.Message):
    await message.answer(
        "🤖 **Универсальный ИИ-Бот Готов!**\n\n"
        "📜 **Команды:**\n"
        "🔹 Просто текст — общение с Gemini\n"
        "🔹 `/groq Текст` — быстрое общение с Llama через Groq\n"
        "🔹 `/photo Промпт` — генерация картинок через Pollinations AI\n"
        "🔹 `/geminiphoto Промпт` — улучшение промпта через Gemini + генерация фото"
    )

# Команда /photo (Чистый Pollinations AI)
@dp.message(Command("photo"))
async def photo_cmd(message: types.Message):
    prompt = message.text.replace("/photo", "").strip()
    if not prompt:
        return await message.answer("⚠️ Напиши промпт, например: `/photo cyberpunk cat`")
        
    status_msg = await message.answer("🎨 Рисую картину через Pollinations...")
    
    # Формируем прямую ссылку (Pollinations генерирует на лету при обращении к URL)
    encoded_prompt = requests.utils.quote(prompt)
    photo_url = f"https://pollinations.ai{encoded_prompt}?width=1080&height=1080&nologo=true"
    
    try:
        await message.reply_photo(photo=photo_url, caption=f"🖼 По запросу: *{prompt}*", parse_mode="Markdown")
        await status_msg.delete()
    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка отправки фото: {e}")

# Команда /geminiphoto (Улучшение промпта через Gemini + Pollinations)
@dp.message(Command("geminiphoto"))
async def gemini_photo_cmd(message: types.Message):
    user_prompt = message.text.replace("/geminiphoto", "").strip()
    if not user_prompt:
        return await message.answer("⚠️ Напиши идею, например: `/geminiphoto кот в космосе`")
        
    status_msg = await message.answer("🧠 Gemini улучшает твой промпт для нейросети...")
    
    # Просим Gemini сделать красивый английский промпт
    improving_query = f"Переведи на английский и добавь деталей для генератора картинок (сделай cinematic, 8k, detailed). Выдай ТОЛЬКО итоговый промпт на английском, без лишних слов: {user_prompt}"
    enhanced_prompt = await asyncio.to_thread(ask_gemini, improving_query)
    
    await status_msg.edit_text("🎨 Робот Pollinations генерирует улучшенное фото...")
    
    encoded_prompt = requests.utils.quote(enhanced_prompt.strip())
    photo_url = f"https://pollinations.ai{encoded_prompt}?width=1080&height=1080&nologo=true"
    
    try:
        await message.reply_photo(photo=photo_url, caption=f"✨ **Идея:** {user_prompt}\n🚀 **Промпт Gemini:** _{enhanced_prompt.strip()}_", parse_mode="Markdown")
        await status_msg.delete()
    except Exception as e:
        await status_msg.edit_text(f"❌ Не удалось создать фото: {e}")

# Команда /groq (Общение с Llama)
@dp.message(Command("groq"))
async def groq_cmd(message: types.Message):
    text = message.text.replace("/groq", "").strip()
    if not text:
        return await message.answer("⚠️ Напиши текст после команды, например: `/groq привет`")
    
    status_msg = await message.answer("⚡ Думаю через Groq...")
    reply = await asyncio.to_thread(ask_groq, text)
    await status_msg.edit_text(reply)

# Обычные текстовые сообщения уходят в Gemini
@dp.message()
async def text_cmd(message: types.Message):
    if message.text.startswith("/"):
        return
        
    status_msg = await message.answer("🧠 Думаю через Gemini...")
    reply = await asyncio.to_thread(ask_gemini, message.text)
    await status_msg.edit_text(reply)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
