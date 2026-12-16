# Fence Estimator

Pet-проект: сервис расчёта смет на заборы, ворота и калитки. Веб-интерфейс, REST API и Telegram-бот используют общую логику расчёта и формируют PDF. Все цены и названия вымышлены.

**Стек:** Python 3.13, Django, Django REST Framework, SQLite, reportlab, python-telegram-bot, Docker, GitHub Actions.

## Запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_prices      # демо-прайс
python manage.py createsuperuser
python manage.py runserver
```

Веб: http://127.0.0.1:8000, админка: `/admin/`. Бот (нужен `TELEGRAM_BOT_TOKEN` от @BotFather): `python manage.py runbot`.

Docker: `cp .env.example .env`, замените `DJANGO_SECRET_KEY`, затем `docker compose up --build`. Суперпользователь: `docker compose exec web python manage.py createsuperuser`. Compose запускает dev-сервер и подходит только для локальной работы.

## API

Авторизация: сессия или Basic.

| Метод | URL | Действие |
|---|---|---|
| GET, POST | `/api/estimates/` | список, создать |
| GET, DELETE | `/api/estimates/{id}/` | получить, удалить |
| GET | `/api/prices/` | прайс |
| POST, PATCH, DELETE | `/api/prices/…` | только staff |

```bash
curl -u USER:PASSWORD http://127.0.0.1:8000/api/estimates/ \
  -H "Content-Type: application/json" \
  -d '{"customer": "Тест", "spec": {"sections": [{"length": 20, "filling": "sheet", "install": "piles"}], "delivery": 5000}}'
```

## Устройство

```
estimates/
  services/spec.py        параметры заказа и их валидация
  services/calculator.py  расход материалов (без Django)
  services/estimates.py   расчёт + цены + сохранение в транзакции
  services/pdf.py         PDF в памяти
  bot/dialog.py           сценарий бота (без Telegram)
  api/                    REST API
  views.py, forms.py      веб-интерфейс
```

Решения:

- **Цена копируется в строку сметы**, поэтому изменение прайса не меняет старые сметы.
- **Округление после суммирования** по всем участкам, чтобы не закладывать лишний материал.
- **Расчёт отделён от Django и Telegram** и тестируется без базы и сети.
- **Нет редактирования смет**: для новых параметров создаётся новая смета.

## Проверки

```bash
python manage.py test
ruff check .
python manage.py makemigrations --check
```

## ЧАВО

**«В прайсе нет позиций».** Выполните `python manage.py seed_prices` или добавьте позицию с указанным кодом в админке.

**Как поменять цену?** В админке, раздел «Прайс-лист».

**Бот не отвечает.** Проверьте токен и что запущен только один экземпляр `runbot`.

## Ограничения и планы

- Бот доступен всем, кто его найдёт, и не ограничивает частоту запросов.
- Все пользователи веб-интерфейса видят все сметы.
- Состояние диалога бота хранится в памяти и теряется при перезапуске.
- Дальше: PostgreSQL, gunicorn, роли пользователей, OpenAPI-схема.

Шрифты DejaVu распространяются по своей свободной лицензии (`estimates/fonts/LICENSE`).
