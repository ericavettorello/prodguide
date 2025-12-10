# Инструкция по загрузке проекта на GitHub

## 📋 Подготовка проекта

Проект уже подготовлен для загрузки на GitHub:
- ✅ Удалены тестовые файлы (`test_*.py`)
- ✅ Удалены локальные скрипты (`activate_venv.ps1`, `install_dependencies.ps1`)
- ✅ Настроен `.gitignore` (игнорируются `venv/`, `.env`, `logs/`, `__pycache__/`)
- ✅ Создан `.env.example` для примера конфигурации
- ✅ Добавлен `LICENSE` (MIT)

## 🚀 Загрузка на GitHub

### 1. Инициализация Git репозитория (если еще не сделано)

```bash
git init
```

### 2. Добавление всех файлов

```bash
git add .
```

### 3. Первый коммит

```bash
git commit -m "Initial commit: ProdGuide AI Telegram Bot"
```

### 4. Добавление удаленного репозитория

```bash
git remote add origin https://github.com/ericavettorello/prodguide.git
```

### 5. Проверка удаленного репозитория

```bash
git remote -v
```

Должно показать:
```
origin  https://github.com/ericavettorello/prodguide.git (fetch)
origin  https://github.com/ericavettorello/prodguide.git (push)
```

### 6. Загрузка на GitHub

```bash
git branch -M main
git push -u origin main
```

Если возникнет ошибка аутентификации, используйте Personal Access Token:
1. Создайте токен на https://github.com/settings/tokens
2. Используйте токен вместо пароля при push

## 📁 Структура файлов в репозитории

```
prodguide/
├── .gitignore              # Игнорируемые файлы
├── .env.example            # Пример конфигурации
├── LICENSE                 # MIT License
├── README.md               # Основная документация
├── requirements.txt        # Зависимости Python
├── bot.py                 # Главный файл бота
├── config.py              # Конфигурация
├── database.py            # Настройка БД
├── models.py              # Модели БД
├── CONVERSATION_HISTORY.md
├── DATA_FILES_EXPLANATION.md
├── DATABASE_SETUP.md
├── DB_TROUBLESHOOTING.md
├── GITHUB_SETUP.md        # Эта инструкция
├── services/              # Сервисы бота
│   ├── __init__.py
│   ├── catalog_loader.py
│   ├── db_service.py
│   ├── faq_loader.py
│   ├── llm_client.py
│   ├── logger.py
│   └── user_memory.py
└── data/                  # Данные проекта
    ├── ai_product_consultant_instructions.json
    ├── catalog_fermer_50.xlsx
    ├── faq_20.xlsx
    └── user_memory.json   # Игнорируется (.gitignore)
```

## ⚠️ Важные замечания

1. **`.env` файл НЕ попадет в репозиторий** (добавлен в `.gitignore`)
   - Используйте `.env.example` как шаблон
   - Каждый разработчик создает свой `.env` локально

2. **`data/user_memory.json` НЕ попадет в репозиторий**
   - Файл создается автоматически при работе бота
   - Данные хранятся в PostgreSQL

3. **Папка `venv/` НЕ попадет в репозиторий**
   - Каждый разработчик создает свое виртуальное окружение
   - Используйте `requirements.txt` для установки зависимостей

4. **Логи НЕ попадут в репозиторий**
   - Папка `logs/` игнорируется

## 🔄 Обновление репозитория

После внесения изменений:

```bash
git add .
git commit -m "Описание изменений"
git push origin main
```

## 📝 Рекомендации

1. **Описание репозитория на GitHub:**
   ```
   Telegram-бот с AI-консультантом по продуктам на базе aiogram и OpenAI GPT
   ```

2. **Топики (Topics) для репозитория:**
   - `telegram-bot`
   - `aiogram`
   - `openai`
   - `postgresql`
   - `python`
   - `ai-assistant`

3. **Добавьте badges в README.md** (опционально):
   ```markdown
   ![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
   ![License](https://img.shields.io/badge/license-MIT-green.svg)
   ```

## ✅ Проверка перед загрузкой

Убедитесь что:
- [ ] `.env` не добавлен в репозиторий
- [ ] `venv/` не добавлена в репозиторий
- [ ] `logs/` не добавлена в репозиторий
- [ ] `__pycache__/` не добавлена в репозиторий
- [ ] `.env.example` создан и заполнен
- [ ] `README.md` актуален
- [ ] Все тестовые файлы удалены

Проверить что будет загружено:
```bash
git status
```

