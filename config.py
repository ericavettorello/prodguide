"""
Конфигурация бота ProdGuide AI
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    """Настройки через Pydantic для валидации"""
    
    # Telegram Bot (поддержка обоих вариантов имен)
    # Pydantic автоматически читает из .env, но мы также поддерживаем прямые имена
    telegram_bot_token: str = ""
    bot_token: str = ""
    
    # OpenAI API
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://openai.api.proxyapi.ru/v1"
    
    # Database PostgreSQL
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "prodguide_ai"
    db_user: str = "prodguide_user"
    db_pass: str = "password"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    def __init__(self, **kwargs):
        """Инициализация с чтением альтернативных имен переменных из .env"""
        # Сначала читаем стандартные имена через Pydantic
        super().__init__(**kwargs)
        
        # Затем дополняем значениями из альтернативных имен, если основные пустые
        # Pydantic автоматически читает telegram_bot_token из TELEGRAM_BOT_TOKEN
        # Но мы также поддерживаем BOT_TOKEN
        if not self.telegram_bot_token and not self.bot_token:
            token = os.getenv("BOT_TOKEN", "") or os.getenv("TELEGRAM_BOT_TOKEN", "")
            if token:
                self.telegram_bot_token = token
        
        # Читаем OPENAI_API_KEY если openai_api_key не установлен
        if not self.openai_api_key:
            api_key = os.getenv("OPENAI_API_KEY", "")
            if api_key:
                self.openai_api_key = api_key
        
        # Читаем OPENAI_BASE_URL если openai_base_url не установлен или имеет значение по умолчанию
        base_url_env = os.getenv("OPENAI_BASE_URL", "")
        if base_url_env:
            self.openai_base_url = base_url_env
        elif not self.openai_base_url or self.openai_base_url == "":
            # Если не установлено, используем прокси по умолчанию
            self.openai_base_url = "https://openai.api.proxyapi.ru/v1"
        
        # Настройки БД читаем из окружения
        # ВАЖНО: Pydantic автоматически читает db_* из DB_* переменных окружения
        # Но мы перезаписываем значениями напрямую из os.getenv для гарантии правильного чтения
        db_host_env = os.getenv("DB_HOST", "")
        if db_host_env:
            self.db_host = db_host_env.strip()
        
        db_port_env = os.getenv("DB_PORT", "")
        if db_port_env:
            try:
                self.db_port = int(db_port_env.strip())
            except ValueError:
                pass
        
        db_name_env = os.getenv("DB_NAME", "")
        if db_name_env:
            self.db_name = db_name_env.strip()
        
        db_user_env = os.getenv("DB_USER", "")
        if db_user_env:
            self.db_user = db_user_env.strip()
        
        # ВАЖНО: Пароль читаем напрямую из окружения и очищаем от пробелов и кавычек
        # Поддерживаем оба варианта: DB_PASS и DB_PASSWORD (для совместимости)
        db_pass_env = os.getenv("DB_PASS", "") or os.getenv("DB_PASSWORD", "")
        if db_pass_env:
            # Убираем возможные пробелы и кавычки, но сохраняем сам пароль как есть
            cleaned_pass = db_pass_env.strip().strip('"').strip("'")
            # Если после очистки пароль не пустой, используем его
            if cleaned_pass:
                self.db_pass = cleaned_pass
        # Если пароль не установлен и используется значение по умолчанию "password",
        # это может быть проблемой - оставляем как есть, пользователь должен установить правильный пароль
    
    def get_telegram_bot_token(self) -> str:
        """Возвращает токен бота из любого доступного источника"""
        return self.telegram_bot_token or self.bot_token or os.getenv("BOT_TOKEN", "") or os.getenv("TELEGRAM_BOT_TOKEN", "")
    
    @property
    def db_url_async(self) -> str:
        """URL для асинхронного подключения к PostgreSQL"""
        from urllib.parse import quote_plus
        # URL-кодируем пароль для безопасной передачи
        encoded_password = quote_plus(str(self.db_pass))
        return (
            f"postgresql+asyncpg://{self.db_user}:{encoded_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


# Создаем экземпляр настроек
settings = Settings()


class Config:
    """Класс конфигурации бота"""
    
    # ========== Telegram Bot ==========
    BOT_TOKEN = settings.get_telegram_bot_token() or os.getenv("BOT_TOKEN", "")
    
    # ========== OpenAI API ==========
    OPENAI_API_KEY = settings.openai_api_key or os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = settings.openai_model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    OPENAI_BASE_URL = settings.openai_base_url or os.getenv("OPENAI_BASE_URL", "https://openai.api.proxyapi.ru/v1")
    
    # ========== Database ==========
    DB_HOST = settings.db_host
    DB_PORT = settings.db_port
    DB_NAME = settings.db_name
    DB_USER = settings.db_user
    DB_PASS = settings.db_pass
    
    # Настройки генерации ответов LLM
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1000"))
    LLM_TOP_P = float(os.getenv("LLM_TOP_P", "1.0"))
    
    # ========== Пути к файлам данных ==========
    BASE_DIR = Path(__file__).parent
    DATA_DIR = BASE_DIR / "data"
    
    CATALOG_PATH = os.getenv("CATALOG_PATH", str(DATA_DIR / "catalog_fermer_50.xlsx"))
    FAQ_PATH = os.getenv("FAQ_PATH", str(DATA_DIR / "faq_20.xlsx"))
    INSTRUCTIONS_PATH = os.getenv("INSTRUCTIONS_PATH", str(DATA_DIR / "ai_product_consultant_instructions.json"))
    USER_MEMORY_PATH = os.getenv("USER_MEMORY_PATH", str(DATA_DIR / "user_memory.json"))
    
    # ========== Настройки работы с каталогом ==========
    MAX_PRODUCTS_IN_RESPONSE = int(os.getenv("MAX_PRODUCTS_IN_RESPONSE", "5"))
    MAX_PRODUCTS_IN_SEARCH = int(os.getenv("MAX_PRODUCTS_IN_SEARCH", "10"))
    SHOW_ONLY_AVAILABLE = os.getenv("SHOW_ONLY_AVAILABLE", "true").lower() == "true"
    
    # ========== Настройки поиска ==========
    SEARCH_MIN_SCORE = float(os.getenv("SEARCH_MIN_SCORE", "0.5"))
    ENABLE_FUZZY_SEARCH = os.getenv("ENABLE_FUZZY_SEARCH", "true").lower() == "true"
    
    # ========== Настройки пользовательской памяти ==========
    ENABLE_USER_MEMORY = os.getenv("ENABLE_USER_MEMORY", "true").lower() == "true"
    MEMORY_AUTO_SAVE = os.getenv("MEMORY_AUTO_SAVE", "true").lower() == "true"
    
    # ========== Настройки логирования ==========
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
    LOG_FILE = os.getenv("LOG_FILE", str(BASE_DIR / "logs" / "bot.log"))
    ENABLE_CONSOLE_LOG = os.getenv("ENABLE_CONSOLE_LOG", "true").lower() == "true"
    
    # ========== Настройки производительности ==========
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    RETRY_DELAY = float(os.getenv("RETRY_DELAY", "1.0"))
    
    # ========== Дополнительные настройки ==========
    DEBUG_MODE = os.getenv("DEBUG_MODE", "false").lower() == "true"
    ADMIN_USER_IDS = [
        int(uid.strip()) 
        for uid in os.getenv("ADMIN_USER_IDS", "").split(",") 
        if uid.strip().isdigit()
    ]
    
    @classmethod
    def validate(cls) -> bool:
        """
        Проверяет, что все необходимые переменные окружения установлены
        
        Returns:
            bool: True если все настройки корректны, False иначе
        """
        errors = []
        
        if not cls.BOT_TOKEN:
            errors.append("⚠️  BOT_TOKEN не установлен в .env")
        
        if not cls.OPENAI_API_KEY:
            errors.append("⚠️  OPENAI_API_KEY не установлен в .env")
        
        # Проверка существования файлов данных
        if not Path(cls.CATALOG_PATH).exists():
            errors.append(f"⚠️  Каталог не найден: {cls.CATALOG_PATH}")
        
        if not Path(cls.INSTRUCTIONS_PATH).exists():
            errors.append(f"⚠️  Файл инструкций не найден: {cls.INSTRUCTIONS_PATH}")
        
        if errors:
            print("\n".join(errors))
            return False
        
        return True
    
    @classmethod
    def get_summary(cls) -> str:
        """
        Возвращает краткую сводку настроек
        
        Returns:
            str: Строка с информацией о настройках
        """
        return f"""
╔════════════════════════════════════════╗
║     Конфигурация ProdGuide AI         ║
╠════════════════════════════════════════╣
║ Telegram Bot: {'✅' if cls.BOT_TOKEN else '❌'}
║ OpenAI API: {'✅' if cls.OPENAI_API_KEY else '❌'}
║ Модель: {cls.OPENAI_MODEL}
║ Прокси: {cls.OPENAI_BASE_URL}
║ Макс. товаров: {cls.MAX_PRODUCTS_IN_RESPONSE}
║ Память пользователей: {'✅' if cls.ENABLE_USER_MEMORY else '❌'}
║ Режим отладки: {'✅' if cls.DEBUG_MODE else '❌'}
╚════════════════════════════════════════╝
        """.strip()
    
    @classmethod
    def ensure_directories(cls) -> None:
        """Создает необходимые директории, если их нет"""
        directories = [
            cls.DATA_DIR,
            Path(cls.LOG_FILE).parent if cls.LOG_FILE else None,
        ]
        
        for directory in directories:
            if directory and not directory.exists():
                directory.mkdir(parents=True, exist_ok=True)

