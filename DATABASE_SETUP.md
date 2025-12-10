# Настройка PostgreSQL для ProdGuide AI

## Требования

- PostgreSQL 12 или выше
- Python 3.10+

## Установка PostgreSQL

### Windows
1. Скачайте PostgreSQL с официального сайта: https://www.postgresql.org/download/windows/
2. Установите PostgreSQL
3. Запомните пароль для пользователя `postgres`

### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
```

### macOS
```bash
brew install postgresql
brew services start postgresql
```

## Создание базы данных

1. **Подключитесь к PostgreSQL:**
```bash
# Windows (через командную строку)
psql -U postgres

# Linux/macOS
sudo -u postgres psql
```

2. **Создайте базу данных и пользователя:**
```sql
-- Создание базы данных
CREATE DATABASE prodguide_ai;

-- Создание пользователя
CREATE USER prodguide_user WITH PASSWORD 'your_secure_password';

-- Выдача прав
GRANT ALL PRIVILEGES ON DATABASE prodguide_ai TO prodguide_user;

-- Выход
\q
```

3. **Подключитесь к новой базе данных:**
```bash
psql -U prodguide_user -d prodguide_ai
```

## Настройка .env

Добавьте в файл `.env` следующие переменные:

```env
# PostgreSQL Database
DB_HOST=localhost
DB_PORT=5432
DB_NAME=prodguide_ai
DB_USER=prodguide_user
DB_PASS=your_secure_password
```

## Проверка подключения

После настройки запустите бота:

```bash
python bot.py
```

Бот автоматически:
- Подключится к базе данных
- Создаст все необходимые таблицы (если их еще нет)
- Начнет логировать взаимодействия

## Структура таблиц

### users
Хранит информацию о пользователях Telegram

### user_memory
Хранит ключевые записи памяти пользователей

### interactions
Лог всех диалогов между пользователями и ботом

### product_logs
Логи действий с товарами (просмотры, рекомендации и т.д.)

## Устранение проблем

### Ошибка подключения
- Проверьте, что PostgreSQL запущен
- Убедитесь, что параметры в `.env` правильные
- Проверьте права доступа пользователя

### Ошибка создания таблиц
- Убедитесь, что пользователь имеет права на создание таблиц
- Проверьте логи бота для детальной информации

### Бот работает без БД
Если база данных недоступна, бот продолжит работу, но логирование в БД будет отключено. Проверьте логи для диагностики.

