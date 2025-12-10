# 🤖 ProdGuide AI

Telegram-бот с AI-консультантом по продуктам на базе **aiogram** и **OpenAI GPT**. Помогает пользователям находить товары из каталога, отвечает на вопросы и запоминает предпочтения.

## ✨ Основные возможности

- 🤖 **AI-консультант** на базе OpenAI GPT с контекстной памятью
- 📦 **Умный поиск** товаров по каталогу из Excel
- 💬 **История диалога** — последние 10 сообщений для контекста
- 💾 **Память пользователя** — сохранение предпочтений в PostgreSQL
- ❓ **FAQ-система** — ответы на частые вопросы
- 📊 **Логирование** — все взаимодействия сохраняются в БД

## 🏗️ Технологии

- **Python 3.8+**
- **aiogram 3.4.1** — Telegram Bot Framework
- **OpenAI API** — генерация ответов
- **PostgreSQL** — база данных (SQLAlchemy async)
- **Pandas** — обработка данных каталога
- **Pydantic** — валидация конфигурации

## 📋 Структура проекта

```
ProdGuide AI/
├── bot.py                      # Главный файл бота
├── config.py                   # Конфигурация (Pydantic)
├── database.py                 # Настройка SQLAlchemy async
├── models.py                   # Модели БД (users, interactions, etc.)
├── services/
│   ├── catalog_loader.py       # Загрузка каталога из Excel
│   ├── faq_loader.py          # Загрузка FAQ
│   ├── llm_client.py          # Клиент OpenAI
│   ├── db_service.py          # Работа с БД
│   └── user_memory.py          # Память пользователей (fallback)
└── data/                       # Данные (каталог, FAQ, инструкции)
```

## 🚀 Быстрый старт

### 1. Установка зависимостей

```bash
python -m venv venv
# Windows PowerShell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Настройка PostgreSQL

Создайте базу данных и пользователя (см. `DATABASE_SETUP.md`):

```sql
CREATE DATABASE prodguide_ai;
CREATE USER prodguide_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE prodguide_ai TO prodguide_user;
```

### 3. Конфигурация

Скопируйте `.env.example` в `.env` и заполните своими данными:

```bash
# Windows PowerShell
Copy-Item .env.example .env

# Linux/Mac
cp .env.example .env
```

Затем отредактируйте `.env` и укажите:
- `BOT_TOKEN` — токен бота от @BotFather
- `OPENAI_API_KEY` — ключ OpenAI API
- Данные для подключения к PostgreSQL

### 4. Запуск

```bash
python bot.py
```

Бот автоматически создаст таблицы в БД при первом запуске.

## 💡 Использование

После запуска в Telegram:

- `/start` — начать работу
- `/help` — справка
- `/catalog` — категории товаров
- `/my_preferences` — сохранённые предпочтения

Просто напишите боту, что ищете:
- *"подбери мягкий сыр для салата до 600 рублей"*
- *"нужен мёд для чая, не слишком сладкий"*
- *"что взять в подарок из мёда и орехов?"*

## 🗄️ База данных

Проект использует PostgreSQL с 4 таблицами:

- **`users`** — информация о пользователях Telegram
- **`user_memory`** — память пользователей (предпочтения)
- **`interactions`** — история всех диалогов
- **`product_logs`** — логи действий с товарами

Подробнее: `DATABASE_SETUP.md`

## 📚 Документация

- `CONVERSATION_HISTORY.md` — как работает история диалога
- `DATA_FILES_EXPLANATION.md` — описание файлов из папки `data/`
- `DB_TROUBLESHOOTING.md` — решение проблем с БД

## 🔧 Конфигурация

Все настройки через переменные окружения в `.env`:

| Переменная | Описание | По умолчанию |
|-----------|----------|--------------|
| `BOT_TOKEN` | Токен Telegram бота | - |
| `OPENAI_API_KEY` | API ключ OpenAI | - |
| `OPENAI_MODEL` | Модель GPT | `gpt-4o-mini` |
| `DB_HOST` | Хост PostgreSQL | `localhost` |
| `DB_PORT` | Порт PostgreSQL | `5432` |
| `DB_NAME` | Имя базы данных | `prodguide_ai` |
| `MAX_PRODUCTS_IN_RESPONSE` | Макс. товаров в ответе | `5` |

## 🛡️ Обработка ошибок

- Бот продолжает работу при недоступности БД
- История диалога опциональна (работает без неё)
- Fallback-ответы при ошибках LLM

## 📦 Зависимости

Основные библиотеки:
- `aiogram==3.4.1`
- `openai>=1.2.0`
- `sqlalchemy[asyncio]`
- `asyncpg`
- `pandas`
- `pydantic`
- `python-dotenv`

Полный список: `requirements.txt`

## 📝 Лицензия

Проект создан в образовательных целях.

---

**Сделано с ❤️ для изучения AI и Telegram ботов**
