# AstoriaBot - Чат-бот для продажи недвижимости

## 📋 Описание

AstoriaBot - это многофункциональный чат-бот для автоматизации продаж квартир в жилом комплексе Astoria. Бот поддерживает работу через Telegram и WhatsApp, интегрирован с Google Sheets для управления данными и предоставляет полный цикл взаимодействия с клиентами.

## ✨ Основные возможности

- 🌐 **Мультиязычность** - поддержка русского и казахского языков
- 📊 **Интеграция с Google Sheets** - динамическое обновление данных о квартирах
- 📱 **Мультиплатформенность** - Telegram и WhatsApp
- 📝 **Система заявок** - автоматический сбор и обработка заявок
- 📨 **Рассылки** - массовые и персонализированные уведомления
- 📈 **Аналитика** - детальная статистика по пользователям и заявкам
- 🔐 **Админ-панель** - управление ботом и контентом

## 🚀 Быстрый старт

### Требования

- Python 3.9+
- PostgreSQL или SQLite
- Google Cloud Account (для Google Sheets API)
- Telegram Bot Token

### Установка

1. **Клонируйте репозиторий**
```bash
git clone https://github.com/yourusername/astoria-bot.git
cd astoria-bot
```

2. **Создайте виртуальное окружение**
```bash
python -m venv venv

# Linux/Mac
source venv/bin/activate

# Windows
venv\Scripts\activate
```

3. **Установите зависимости**
```bash
pip install -r requirements.txt
```

4. **Настройте переменные окружения**
```bash
cp .env.example .env
# Отредактируйте .env файл, добавив ваши данные
```

5. **Настройте Google Sheets API**
- Создайте проект в [Google Cloud Console](https://console.cloud.google.com/)
- Включите Google Sheets API
- Создайте Service Account и скачайте credentials.json
- Поместите credentials.json в корень проекта

6. **Инициализируйте базу данных**
```bash
python -c "from src.database.models import init_db; init_db('sqlite:///astoria_bot.db')"
```

7. **Запустите бота**
```bash
python main.py
```

## 📁 Структура проекта

```
AstoriaBot/
│
├── src/
│   ├── bot/
│   │   ├── handlers.py      # Обработчики команд
│   │   └── keyboards.py     # Клавиатуры бота
│   │
│   ├── database/
│   │   └── models.py        # Модели базы данных
│   │
│   ├── localization/
│   │   └── translations.py  # Переводы RU/KZ
│   │
│   ├── services/
│   │   ├── google_sheets.py # Интеграция с Google Sheets
│   │   └── broadcast.py     # Система рассылок
│   │
│   └── config.py            # Конфигурация
│
├── main.py                  # Точка входа
├── requirements.txt         # Зависимости
├── .env.example            # Пример конфигурации
├── INTEGRATION_GUIDE.md    # Руководство по интеграции
├── TEST_SCENARIOS.md       # Тестовые сценарии
└── README.md               # Этот файл
```

## ⚙️ Конфигурация

### Обязательные параметры (.env)

```env
# Telegram
TELEGRAM_BOT_TOKEN=your_bot_token
MANAGER_TELEGRAM_ID=manager_id
ADMIN_TELEGRAM_IDS=admin1_id,admin2_id

# Google Sheets
GOOGLE_SHEETS_ID=your_spreadsheet_id
GOOGLE_SHEETS_CREDENTIALS_FILE=credentials.json

# Database
DATABASE_URL=sqlite:///astoria_bot.db
```

### Структура Google Sheets

**Лист "Квартиры":**
| Тип квартиры | Площадь (м²) | Цена за м² | Общая стоимость | Этаж | Статус | Планировка |
|--------------|--------------|------------|-----------------|------|--------|------------|
| 1-комнатная  | 45.5         | 450000     | 20475000       | 5    | Свободна | [URL]    |

**Лист "Заявки":** (создается автоматически)
| ID | Дата | Имя | Телефон | Тип квартиры | Telegram ID | Username | Статус | Примечания |

## 🤖 Команды бота

### Пользовательские команды
- `/start` - Запуск бота и главное меню
- Интерактивные кнопки для навигации

### Админские команды
- `/admin` - Админ-панель
- `/stats` - Статистика бота
- `/broadcast` - Создание рассылки

## 📊 Работа с данными

### Google Sheets
Бот автоматически синхронизируется с Google Sheets:
- Данные о квартирах обновляются в реальном времени
- Заявки автоматически добавляются в таблицу
- Изменения в таблице сразу отображаются в боте

### База данных
- **SQLite** - для разработки и малых проектов
- **PostgreSQL** - для продакшена

## 🚀 Развертывание

### Вариант 1: VPS/VDS

1. Подключитесь к серверу:
```bash
ssh user@your-server.com
```

2. Установите зависимости:
```bash
sudo apt update
sudo apt install python3.9 python3-pip postgresql nginx
```

3. Клонируйте проект и настройте:
```bash
git clone https://github.com/yourusername/astoria-bot.git
cd astoria-bot
pip install -r requirements.txt
```

4. Создайте systemd сервис:
```bash
sudo nano /etc/systemd/system/astoriabot.service
```

```ini
[Unit]
Description=AstoriaBot
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/astoria-bot
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

5. Запустите сервис:
```bash
sudo systemctl enable astoriabot
sudo systemctl start astoriabot
```

### Вариант 2: Docker

1. Создайте Dockerfile:
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]
```

2. Соберите и запустите:
```bash
docker build -t astoriabot .
docker run -d --env-file .env astoriabot
```

### Вариант 3: Heroku

1. Создайте Procfile:
```
worker: python main.py
```

2. Деплой:
```bash
heroku create astoria-bot
heroku config:set $(cat .env | xargs)
git push heroku main
heroku ps:scale worker=1
```

## 📈 Мониторинг и логи

### Просмотр логов
```bash
# Systemd
sudo journalctl -u astoriabot -f

# Docker
docker logs -f container_name

# Файловые логи
tail -f logs/bot.log
```

### Метрики для мониторинга
- Время ответа бота
- Количество активных пользователей
- Количество заявок
- Ошибки и исключения

## 🔧 Обслуживание

### Резервное копирование
```bash
# База данных
pg_dump astoria_bot > backup.sql

# SQLite
cp astoria_bot.db backup/astoria_bot_$(date +%Y%m%d).db
```

### Обновление
```bash
git pull origin main
pip install -r requirements.txt
sudo systemctl restart astoriabot
```

## 💰 Стоимость и интеграции

Подробная информация о стоимости интеграций и вариантах развертывания доступна в [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md)

### Бесплатные компоненты:
- ✅ Telegram Bot API
- ✅ Google Sheets API (с лимитами)
- ✅ SQLite база данных
- ✅ Heroku Free Tier (с ограничениями)

### Платные компоненты:
- 💰 WhatsApp Business API (от $25/месяц)
- 💰 VPS/VDS хостинг (от $5/месяц)
- 💰 PostgreSQL managed (от $15/месяц)

## 🧪 Тестирование

Полный набор тестовых сценариев доступен в [TEST_SCENARIOS.md](TEST_SCENARIOS.md)

### Запуск тестов
```bash
# Юнит-тесты
pytest tests/

# Интеграционные тесты
pytest tests/integration/

# Нагрузочное тестирование
locust -f tests/load/locustfile.py
```

## 📞 Поддержка

### Техническая поддержка включает:
- Установка и настройка (включено)
- Обучение администратора (включено)
- 1 месяц поддержки после запуска (включено)

### Дополнительная поддержка:
- Базовая: 5000₽/месяц
- Стандартная: 10000₽/месяц
- Расширенная: 20000₽/месяц

## 📄 Лицензия

Проект разработан для ЖК Astoria. Все права защищены.

## 👥 Команда разработки

- **Архитектура и разработка:** Ваша команда
- **Интеграции:** Google Sheets, Telegram API
- **Тестирование:** QA команда

---

**Версия:** 1.0.0
**Последнее обновление:** Январь 2025

*Для получения помощи создайте issue в репозитории или свяжитесь с командой разработки.*