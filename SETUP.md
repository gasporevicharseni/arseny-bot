# Запуск бота — пошаговая инструкция

## Что нужно получить до деплоя

### 1. Telegram Bot Token
- Открой @BotFather в Telegram
- Напиши /newbot → дай имя → получи токен вида `7412345678:AAF...`

### 2. Твой личный Telegram ID (ADMIN_CHAT_ID)
- Напиши боту @userinfobot
- Он пришлёт твой ID — число вида `123456789`

### 3. Username канала
- Формат: `@arseni_hasparevich`
- Бот должен быть добавлен в канал как администратор с правом публикации

### 4. Anthropic API Key
- Зайди на console.anthropic.com
- Settings → API Keys → Create Key

---

## Деплой на Railway (бесплатно, 5 минут)

1. Зайди на railway.app → создай аккаунт через GitHub
2. New Project → Deploy from GitHub repo
   (или: New Project → Empty Project → Add Service → GitHub Repo)
3. Загрузи три файла: bot.py, requirements.txt, railway.toml
4. В Railway: Variables → добавь переменные:

```
TELEGRAM_BOT_TOKEN   = твой_токен_от_BotFather
TELEGRAM_CHANNEL_ID  = @твой_канал
ADMIN_CHAT_ID        = твой_числовой_id
ANTHROPIC_API_KEY    = твой_ключ_anthropic
POST_HOUR            = 7    (час отправки черновика тебе, по UTC; UTC+3 = ставь на 3 часа меньше)
POST_MINUTE          = 0
```

5. Deploy → бот запустится автоматически

---

## Как это работает каждый день

```
07:00 UTC (10:00 Минск)
       ↓
Бот ищет свежую новость по Meta Ads
       ↓
Генерирует пост в стиле Арсения
       ↓
Присылает тебе в Telegram с тремя кнопками:
  ✅ Опубликовать  →  пост уходит в канал
  🔄 Переписать    →  генерирует новый вариант
  ❌ Пропустить    →  ничего не публикуется
```

---

## Проверка перед первым деплоем

Убедись что бот добавлен в канал как администратор:
- Открой канал → Управление каналом → Администраторы → Добавить
- Найди своего бота по username → дай права на публикацию сообщений
