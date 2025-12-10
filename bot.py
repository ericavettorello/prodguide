"""
Главный файл Telegram бота ProdGuide AI
"""
import asyncio
from pathlib import Path
from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.filters import Command, CommandStart
from config import Config
from database import init_db, close_db
from services.catalog_loader import CatalogLoader
from services.faq_loader import FAQLoader
from services.user_memory import UserMemory
from services.llm_client import LLMClient
from services.logger import logger
from services.db_service import (
    get_or_create_user,
    log_interaction,
    log_product_action,
    update_user_preferences,
    set_user_memory,
    get_user_memory as get_db_user_memory,
    get_conversation_history,
)


# Инициализация компонентов
Config.ensure_directories()

if not Config.validate():
    logger.error("Ошибка конфигурации. Проверьте файл .env")
    print("❌ Ошибка конфигурации. Проверьте файл .env")
    exit(1)

logger.info("Запуск бота ProdGuide AI")
logger.info(f"Режим отладки: {'включен' if Config.DEBUG_MODE else 'выключен'}")
print(Config.get_summary())

# Инициализация сервисов
try:
    catalog_loader = CatalogLoader(Config.CATALOG_PATH)
    logger.info("Каталог загружен")
except Exception as e:
    logger.error(f"Ошибка загрузки каталога: {e}", exc_info=True)
    catalog_loader = None

try:
    faq_loader = FAQLoader(Config.FAQ_PATH)
    logger.info("FAQ загружен")
except Exception as e:
    logger.error(f"Ошибка загрузки FAQ: {e}", exc_info=True)
    faq_loader = None

try:
    user_memory = UserMemory(Config.USER_MEMORY_PATH)
    logger.info("Память пользователей инициализирована")
except Exception as e:
    logger.error(f"Ошибка инициализации памяти: {e}", exc_info=True)
    user_memory = None

try:
    llm_client = LLMClient()
    logger.info("LLM клиент инициализирован")
except Exception as e:
    logger.error(f"Ошибка инициализации LLM клиента: {e}", exc_info=True)
    llm_client = None

# Создаем роутер для обработчиков
router = Router()


@router.message(CommandStart())
async def cmd_start(message: types.Message):
    """Обработчик команды /start"""
    user_id = message.from_user.id
    logger.info(f"Пользователь {user_id} использовал команду /start")
    
    # Получаем или создаем пользователя в БД
    try:
        db_user = await get_or_create_user(message.from_user)
        if db_user:
            logger.debug(f"Пользователь {user_id} обработан в БД")
    except Exception as e:
        logger.error(f"Ошибка при работе с БД в /start: {e}", exc_info=True)
        # Продолжаем работу даже при ошибке БД
    
    # Сохраняем информацию о пользователе
    if user_memory and db_user:
        try:
            profile = user_memory.get_user_memory(user_id)
            profile.setdefault("first_name", message.from_user.first_name)
            profile.setdefault("username", message.from_user.username)
            
            # Сохраняем в БД (пользователь уже создан через get_or_create_user выше)
            if db_user:
                try:
                    import json
                    for key, value in profile.items():
                        value_str = json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value)
                        await set_user_memory(db_user.id, key, value_str)
                    logger.debug(f"Профиль пользователя {db_user.id} сохранен в БД")
                except Exception as e:
                    logger.error(f"Ошибка при сохранении профиля в БД: {e}", exc_info=True)
            
            # Также сохраняем в файл для совместимости
            user_memory.update_user_memory(user_id, **profile)
        except Exception as e:
            logger.error(f"Ошибка при сохранении памяти пользователя: {e}", exc_info=True)
    
    welcome_text = (
        "👋 Привет! Я ProdGuide AI — консультант по фермерским продуктам.\n\n"
        "Напиши, что ты ищешь, например:\n"
        "• «подбери мягкий сыр для салата до 600 рублей»\n"
        "• «нужен мёд для чая, не слишком сладкий»\n"
        "• «что взять в подарок из мёда и орехов?»\n\n"
        "Я помогу подобрать товары из каталога и ответить на вопросы!"
    )
    await message.answer(welcome_text)


@router.message(Command("help"))
async def cmd_help(message: types.Message):
    """Обработчик команды /help"""
    logger.info(f"Пользователь {message.from_user.id} использовал команду /help")
    help_text = (
        "📖 Доступные команды:\n\n"
        "/start - Начать работу с ботом\n"
        "/help - Показать эту справку\n"
        "/catalog - Показать категории товаров\n"
        "/my_preferences - Показать сохранённые предпочтения\n\n"
        "Просто напишите мне, что вы ищете, и я помогу найти подходящие товары!"
    )
    await message.answer(help_text)


@router.message(Command("catalog"))
async def cmd_catalog(message: types.Message):
    """Обработчик команды /catalog"""
    logger.info(f"Пользователь {message.from_user.id} использовал команду /catalog")
    
    if not catalog_loader:
        await message.answer("❌ Каталог временно недоступен.")
        return
    
    products = catalog_loader.get_available_products()
    if not products:
        await message.answer("Каталог пуст или не загружен.")
        return
    
    # Получаем уникальные категории
    categories = catalog_loader.get_categories()
    
    if categories:
        categories_text = "📦 Доступные категории:\n\n" + "\n".join(f"• {cat}" for cat in sorted(categories))
        await message.answer(categories_text)
    else:
        await message.answer("Категории не найдены.")


@router.message(Command("my_preferences"))
async def cmd_preferences(message: types.Message):
    """Обработчик команды /my_preferences"""
    user_id = message.from_user.id
    logger.info(f"Пользователь {user_id} использовал команду /my_preferences")
    
    # Получаем пользователя из БД
    db_user_id = None
    try:
        db_user = await get_or_create_user(message.from_user)
        if db_user:
            db_user_id = db_user.id
    except Exception as e:
        logger.error(f"Ошибка при работе с БД в /my_preferences: {e}", exc_info=True)
    
    profile = {}
    
    # Сначала пытаемся получить из БД
    if db_user_id:
        try:
            db_memory = await get_db_user_memory(db_user_id)
            if db_memory:
                profile = db_memory
        except Exception as e:
            logger.debug(f"Не удалось получить память из БД: {e}")
    
    # Если нет в БД, получаем из файла
    if not profile and user_memory:
        try:
            profile = user_memory.get_user_memory(user_id)
            prefs = user_memory.get_preferences(user_id)
            if prefs:
                profile.setdefault("preferences", prefs)
        except Exception as e:
            logger.error(f"Ошибка при получении памяти из файла: {e}", exc_info=True)
    
    if profile:
        prefs_text = "💾 Ваши сохранённые данные:\n\n"
        if profile.get("first_name"):
            prefs_text += f"• Имя: {profile['first_name']}\n"
        if profile.get("prefers_budget"):
            prefs_text += f"• Предпочитает бюджетные варианты: Да\n"
        if profile.get("purpose"):
            prefs_text += f"• Цель: {profile['purpose']}\n"
        if profile.get("preferences"):
            prefs = profile.get("preferences", {})
            if isinstance(prefs, dict):
                for key, value in prefs.items():
                    prefs_text += f"• {key}: {value}\n"
        await message.answer(prefs_text)
    else:
        await message.answer("У вас пока нет сохранённых предпочтений.")


@router.message(Command("reload_instructions"))
async def cmd_reload_instructions(message: types.Message):
    """Обработчик команды /reload_instructions (только для админов)"""
    user_id = message.from_user.id
    logger.info(f"Пользователь {user_id} попытался перезагрузить инструкции")
    
    # Проверка прав администратора
    if Config.ADMIN_USER_IDS and user_id not in Config.ADMIN_USER_IDS:
        await message.answer("❌ У вас нет прав для выполнения этой команды.")
        return
    
    if llm_client and llm_client.reload_instructions():
        await message.answer("✅ Системная инструкция успешно перезагружена!")
    else:
        await message.answer("❌ Не удалось перезагрузить инструкцию. Проверьте логи.")


@router.message(F.text)
async def handle_query(message: types.Message):
    """Обработчик текстовых сообщений"""
    user_id = message.from_user.id
    user_text = message.text.strip() if message.text else ""
    
    if not user_text:
        await message.answer("Пожалуйста, отправьте текстовое сообщение.")
        return
    
    logger.info(f"Получено сообщение от пользователя {user_id}: {user_text[:50]}...")
    
    # Получаем или создаем пользователя в БД
    db_user_id = None
    try:
        db_user = await get_or_create_user(message.from_user)
        if db_user:
            db_user_id = db_user.id
            # Обновляем last_seen_at
            await update_user_preferences(db_user_id)
    except Exception as e:
        logger.error(f"Ошибка при работе с БД в handle_query: {e}", exc_info=True)
        # Продолжаем работу даже при ошибке БД
    
    # Показываем индикатор печати
    await message.bot.send_chat_action(message.chat.id, "typing")
    
    # Получаем профиль пользователя
    profile = {}
    if user_memory:
        try:
            # Сначала пытаемся получить из БД, если доступна
            if db_user_id:
                try:
                    db_memory = await get_db_user_memory(db_user_id)
                    if db_memory:
                        profile = db_memory
                except Exception as e:
                    logger.debug(f"Не удалось получить память из БД: {e}")
            
            # Если нет в БД, получаем из файла
            if not profile:
                profile = user_memory.get_user_memory(user_id)
            
            # Простое обновление профиля по ключевым словам
            user_text_lower = user_text.lower()
            updated = False
            
            if "дешев" in user_text_lower or "до " in user_text_lower or "бюджет" in user_text_lower:
                profile["prefers_budget"] = True
                updated = True
            
            if "подарок" in user_text_lower or "подар" in user_text_lower:
                profile["purpose"] = "gift"
                updated = True
            
            # Сохраняем обновления в БД, если доступна
            # ВАЖНО: Убеждаемся, что пользователь существует в БД перед сохранением памяти
            if updated and db_user_id:
                try:
                    # Проверяем, что пользователь существует в БД
                    db_user_check = await get_or_create_user(message.from_user)
                    if db_user_check:
                        import json
                        for key, value in profile.items():
                            value_str = json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value)
                            await set_user_memory(db_user_check.id, key, value_str)
                        logger.debug(f"Память пользователя {db_user_check.id} сохранена в БД")
                    else:
                        logger.warning(f"Не удалось создать/получить пользователя {user_id} для сохранения памяти")
                except Exception as e:
                    logger.error(f"Ошибка при сохранении памяти в БД: {e}", exc_info=True)
            
            # Также сохраняем в файл для совместимости
            if updated:
                user_memory.update_user_memory(user_id, **profile)
                
        except Exception as e:
            logger.error(f"Ошибка при получении памяти пользователя: {e}", exc_info=True)
    
    # Комплексный поиск по каталогу
    catalog_results = []
    if catalog_loader and user_text:
        try:
            catalog_results = catalog_loader.search(
                query=user_text,
                max_results=Config.MAX_PRODUCTS_IN_SEARCH,
                only_available=Config.SHOW_ONLY_AVAILABLE
            )
            catalog_results = catalog_results[:Config.MAX_PRODUCTS_IN_RESPONSE]
        except Exception as e:
            logger.error(f"Ошибка поиска в каталоге: {e}", exc_info=True)
    
    # Поиск по FAQ
    faq_results = []
    if faq_loader and user_text:
        try:
            faq_results = faq_loader.search(
                query=user_text,
                max_results=3
            )
        except Exception as e:
            logger.error(f"Ошибка поиска в FAQ: {e}", exc_info=True)
    
    # Получаем историю диалога (последние 10 сообщений)
    conversation_history = []
    if db_user_id:
        try:
            conversation_history = await get_conversation_history(db_user_id, limit=10)
            if conversation_history:
                logger.debug(f"Получена история диалога для пользователя {db_user_id}: {len(conversation_history)} сообщений")
        except Exception as e:
            logger.error(f"Ошибка при получении истории диалога для пользователя {db_user_id}: {e}", exc_info=True)
            # Продолжаем работу без истории при ошибке
    
    # Генерируем ответ через LLM
    answer = None
    try:
        if not llm_client:
            logger.error("LLM клиент не инициализирован")
            raise Exception("LLM клиент недоступен")
        
        logger.debug(f"Генерация ответа для пользователя {user_id}")
        answer = llm_client.generate_response(
            user_message=user_text,
            catalog_info=catalog_results,
            user_memory=profile,
            faq_info=faq_results,
            conversation_history=conversation_history
        )
        
        await message.answer(answer)
        logger.info(f"Ответ отправлен пользователю {user_id}")
        
    except Exception as e:
        logger.error(f"Ошибка обработки сообщения от пользователя {user_id}: {e}", exc_info=True)
        
        # Fallback ответ при ошибке LLM
        fallback_lines = ["Произошла ошибка при обращении к ИИ 😔"]
        
        if catalog_results:
            fallback_lines.append("\nНо я нашёл несколько подходящих товаров:")
            for p in catalog_results[:3]:
                name = p.get('name', 'N/A')
                price = p.get('price_rub', 0)
                category = p.get('category', '')
                line = f"• {name} — {price} ₽"
                if category:
                    line += f" ({category})"
                fallback_lines.append(line)
        else:
            fallback_lines.append("\nПока не удалось найти товары по запросу.")
            fallback_lines.append("Попробуйте переформулировать запрос или используйте команду /catalog")
        
        answer = "\n".join(fallback_lines)
        await message.answer(answer)
    
    # Логируем взаимодействие в БД (не блокируем работу бота при ошибках)
    try:
        extra_context = {}
        if catalog_results:
            extra_context["products_found"] = len(catalog_results)
            extra_context["products"] = [
                {
                    "sku": p.get("sku"),
                    "name": p.get("name"),
                    "price": p.get("price_rub"),
                }
                for p in catalog_results[:5]
            ]
        if faq_results:
            extra_context["faq_found"] = len(faq_results)
        
        await log_interaction(
            user_id=db_user_id,
            user_message=user_text,
            bot_response=answer or "Ошибка генерации ответа",
            extra_context=extra_context if extra_context else None,
        )
    except Exception as e:
        logger.error(f"Ошибка при логировании взаимодействия в БД: {e}", exc_info=True)
        # Продолжаем работу даже при ошибке логирования
    
    # Логируем действия с товарами (если есть найденные товары)
    if catalog_results:
        try:
            for product in catalog_results[:Config.MAX_PRODUCTS_IN_RESPONSE]:
                product_sku = product.get("sku", "unknown")
                await log_product_action(
                    user_id=db_user_id,
                    product_sku=product_sku,
                    action="recommend",
                    meta={
                        "name": product.get("name"),
                        "price": product.get("price_rub"),
                        "category": product.get("category"),
                    },
                )
        except Exception as e:
            logger.error(f"Ошибка при логировании действий с товарами: {e}", exc_info=True)
            # Продолжаем работу даже при ошибке логирования


async def main():
    """Главная функция запуска бота"""
    logger.info("=" * 50)
    logger.info("Бот ProdGuide AI запущен")
    logger.info("=" * 50)
    print("🤖 Бот запущен...")
    
    # Инициализация базы данных
    try:
        await init_db()
        print("✅ База данных подключена")
    except Exception as e:
        logger.error(f"Ошибка подключения к базе данных: {e}", exc_info=True)
        print(f"⚠️  Предупреждение: База данных недоступна. Бот будет работать без БД.")
        print(f"   Ошибка: {e}")
        # Продолжаем работу даже без БД
    
    print("📡 Ожидание сообщений...")
    
    bot = Bot(token=Config.BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    
    try:
        await dp.start_polling(bot)
    except KeyboardInterrupt:
        logger.info("Получен сигнал остановки (KeyboardInterrupt)")
        print("\n🛑 Остановка бота...")
    except Exception as e:
        logger.critical(f"Критическая ошибка бота: {e}", exc_info=True)
        print(f"❌ Ошибка: {e}")
        if Config.DEBUG_MODE:
            import traceback
            traceback.print_exc()
    finally:
        await bot.session.close()
        try:
            await close_db()
        except Exception as e:
            logger.error(f"Ошибка при закрытии БД: {e}", exc_info=True)
        logger.info("Бот остановлен")


if __name__ == "__main__":
    asyncio.run(main())

