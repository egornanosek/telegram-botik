import os
import logging
import asyncio
import aiohttp
from aiogram import Bot, Dispatcher, types, Router
from aiogram.enums import ParseMode
from aiogram.filters import Command

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Конфигурация из переменных окружения
TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY')
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

# Проверка наличия токенов
if not TELEGRAM_TOKEN or not OPENROUTER_API_KEY:
    raise ValueError("Не установлены TELEGRAM_TOKEN или OPENROUTER_API_KEY")

# Инициализация бота и диспетчера
bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

# Модель для использования
MODEL = "google/gemini-2.0-flash-exp:free"


async def get_llm_response(user_message: str) -> str:
    """
    Получение ответа от LLM через OpenRouter API
    """
    try:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "HTTP-Referer": "https://github.com/your-repo",
            "X-Title": "Telegram AI Bot"
        }

        data = {
            "model": MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": "Ты полезный AI-ассистент. Отвечай вежливо и информативно."
                },
                {
                    "role": "user",
                    "content": user_message
                }
            ],
            "max_tokens": 1000,
            "temperature": 0.7
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                    OPENROUTER_API_URL,
                    headers=headers,
                    json=data,
                    timeout=aiohttp.ClientTimeout(total=60)
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    return result['choices'][0]['message']['content']
                else:
                    error_text = await response.text()
                    logger.error(f"OpenRouter API error: {response.status} - {error_text}")
                    return f"Ошибка API: {response.status}. Попробуйте позже."

    except asyncio.TimeoutError:
        logger.error("Timeout при обращении к OpenRouter API")
        return "Извините, сервер перегружен. Попробуйте позже."
    except Exception as e:
        logger.error(f"Ошибка при обращении к LLM: {e}")
        return "Извините, произошла ошибка при обработке вашего запроса. Попробуйте позже."


# Обработчик команды /start
@router.message(Command("start"))
async def send_welcome(message: types.Message):
    welcome_text = """
🤖 Привет! Я AI-бот с интеграцией языковой модели.

Я могу:
• Отвечать на ваши вопросы
• Помогать с различными задачами
• Общаться на разные темы

Просто напишите мне сообщение, и я постараюсь помочь!

Используйте /help для просмотра доступных команд.
    """
    await message.answer(welcome_text)


# Обработчик команды /help
@router.message(Command("help"))
async def send_help(message: types.Message):
    help_text = """
📚 Доступные команды:

/start - Начать работу с ботом
/help - Получить справку по командам
/about - Информация о боте

💡 Просто отправьте любое текстовое сообщение, и я обработаю его с помощью AI-модели.
    """
    await message.answer(help_text)


# Обработчик команды /about
@router.message(Command("about"))
async def send_about(message: types.Message):
    about_text = f"""
ℹ️ Информация о боте:

• Создан с использованием aiogram
• Интегрирован с OpenRouter API
• Используемая модель: {MODEL}
• Работает в Docker-контейнере

Это демонстрационный бот с интеграцией языковых моделей.
    """
    await message.answer(about_text)


# Обработчик текстовых сообщений
@router.message()
async def handle_text_message(message: types.Message):
    # Игнорируем команды (они уже обрабатываются выше)
    if message.text and message.text.startswith('/'):
        return

    user_id = message.from_user.id
    user_message = message.text

    logger.info(f"Получено сообщение от пользователя {user_id}: {user_message}")

    # Отправляем статус "печатает"
    await bot.send_chat_action(message.chat.id, 'typing')

    try:
        # Получаем ответ от LLM
        llm_response = await get_llm_response(user_message)

        # Отправляем ответ пользователю
        await message.answer(llm_response, parse_mode=ParseMode.MARKDOWN)

        logger.info(f"Ответ отправлен пользователю {user_id}")

    except Exception as e:
        logger.error(f"Ошибка при обработке сообщения: {e}")
        await message.answer(
            "❌ Произошла ошибка при обработке вашего запроса. "
            "Попробуйте еще раз или обратитесь позже."
        )


async def main():
    # Запуск бота
    logger.info("Бот запускается...")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())