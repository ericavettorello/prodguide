"""
Настройка подключения к PostgreSQL через SQLAlchemy async
"""
import os
from contextlib import asynccontextmanager
from urllib.parse import quote_plus
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base
from config import settings, Config
from services.logger import logger

# Базовый класс для моделей
Base = declarative_base()

# Создаем асинхронный engine
# Используем настройки из settings (Pydantic) или Config (fallback)
# URL-кодируем пароль для безопасной передачи в URL
def build_db_url():
    """Строит URL подключения к БД с правильным кодированием"""
    # Берем значения напрямую из settings (они уже правильно прочитаны)
    user = settings.db_user
    password = settings.db_pass
    host = settings.db_host
    port = settings.db_port
    database = settings.db_name
    
    # ВАЖНО: Проверяем, что пароль не пустой и не равен значению по умолчанию
    # Если пароль равен "password" (значение по умолчанию), пытаемся прочитать из окружения
    # Поддерживаем оба варианта: DB_PASS и DB_PASSWORD
    if not password or password == "password":
        # Пытаемся прочитать напрямую из окружения как fallback
        password_env = os.getenv("DB_PASS", "") or os.getenv("DB_PASSWORD", "")
        if password_env:
            password = password_env.strip().strip('"').strip("'")
            # Обновляем значение в settings для последующего использования
            settings.db_pass = password
    
    # Проверяем, что пароль установлен
    if not password or password == "password":
        logger.error(
            "❌ Пароль БД не установлен или использует значение по умолчанию 'password'! "
            "Установите правильный DB_PASS в файле .env"
        )
    
    # URL-кодируем пароль для безопасной передачи (на случай спецсимволов)
    # ВАЖНО: quote_plus правильно обрабатывает специальные символы в пароле
    encoded_password = quote_plus(str(password)) if password else ""
    
    db_url = (
        f"postgresql+asyncpg://{user}:{encoded_password}"
        f"@{host}:{port}/{database}"
    )
    
    # Логируем информацию о подключении (без пароля) для отладки
    logger.info(f"Подключение к БД: {user}@{host}:{port}/{database}")
    logger.debug(f"Пароль установлен: {'Да' if password and password != 'password' else 'Нет'}")
    
    return db_url

db_url = build_db_url()

# Логируем информацию о подключении (без пароля)
logger.info(f"Подключение к БД: {Config.DB_USER}@{Config.DB_HOST}:{Config.DB_PORT}/{Config.DB_NAME}")

engine = create_async_engine(
    db_url,
    echo=False,  # Установить True для отладки SQL запросов
    pool_pre_ping=True,  # Проверка соединения перед использованием
    pool_size=10,
    max_overflow=20,
)

# Создаем фабрику сессий
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@asynccontextmanager
async def get_session():
    """
    Асинхронный контекстный менеджер для получения сессии БД
    
    Usage:
        async with get_session() as session:
            # работа с session
            await session.commit()
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """
    Инициализация базы данных - создание всех таблиц
    
    Вызывается при запуске бота для создания таблиц, если их еще нет
    """
    try:
        # Проверяем подключение перед созданием таблиц
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("✅ База данных инициализирована, таблицы созданы")
        return True
    except Exception as e:
        error_msg = str(e)
        # Более информативные сообщения об ошибках
        if "password authentication failed" in error_msg.lower():
            logger.error(
                "❌ Ошибка аутентификации: Неверный пароль для пользователя БД. "
                "Проверьте DB_PASS в файле .env"
            )
        elif "could not connect" in error_msg.lower() or "connection refused" in error_msg.lower():
            logger.error(
                "❌ Ошибка подключения: Не удалось подключиться к серверу БД. "
                "Проверьте DB_HOST и DB_PORT в файле .env, убедитесь что PostgreSQL запущен"
            )
        elif "database" in error_msg.lower() and "does not exist" in error_msg.lower():
            logger.error(
                "❌ Ошибка: База данных не существует. "
                "Создайте базу данных согласно инструкции в DATABASE_SETUP.md"
            )
        else:
            logger.error(f"❌ Ошибка инициализации базы данных: {error_msg}", exc_info=True)
        raise


async def close_db():
    """Закрытие соединений с базой данных"""
    await engine.dispose()
    logger.info("Соединения с базой данных закрыты")

