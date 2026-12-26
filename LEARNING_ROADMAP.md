# Roadmap обучения для Flask CRM проектов

Этот roadmap построен вокруг твоего текущего проекта: Flask, PostgreSQL, SQLAlchemy, Jinja2, Git, Render, Excel-экспорт и базовая CRM-логика. Цель не просто "выучить технологии", а научиться уверенно создавать похожие проекты с нуля.

## Как проходить roadmap

Рекомендуемый темп: 8-12 недель, по 5-8 часов в неделю.

Подход:

1. Читаешь тему.
2. Смотришь официальный источник.
3. Делаешь маленькое упражнение.
4. Возвращаешься в свой CRM-проект и находишь похожее место.
5. Пишешь короткую заметку: "что понял, где применил".

## Общая карта

```mermaid
flowchart TD
    A["Python основы"] --> B["HTTP и веб"]
    B --> C["Flask routes/forms/templates"]
    C --> D["SQL и PostgreSQL"]
    D --> E["SQLAlchemy ORM"]
    E --> F["CRUD архитектура"]
    F --> G["Миграции БД"]
    G --> H["Auth и безопасность"]
    H --> I["Frontend basics"]
    I --> J["Deploy на Render"]
    J --> K["Тесты и рефакторинг"]
```

## Уровень 1. Python для backend

### Что изучить

- функции;
- словари и списки;
- циклы;
- условия;
- работа с датами;
- исключения `try/except`;
- импорт модулей;
- виртуальное окружение;
- чтение traceback.

### Почему это важно для твоего проекта

В проекте постоянно используются:

```python
request.form.get("field")
session.get("offer_items", [])
for item in offer_items:
    ...
try:
    qty = float(value)
except ValueError:
    continue
```

Если уверенно понимать словари, списки и исключения, станет намного легче читать `app.py`.

### Практика

Сделай отдельный файл `practice.py` и реализуй:

- список товаров;
- добавление одинакового товара несколько раз;
- подсчет общей суммы;
- удаление строки по `row_id`.

Это повторяет логику твоего `/new_offer`.

### Где читать

- Python tutorial: https://docs.python.org/3/tutorial/
- datetime: https://docs.python.org/3/library/datetime.html
- venv: https://docs.python.org/3/library/venv.html

## Уровень 2. HTTP и веб-основа

### Что изучить

- что такое URL;
- что такое GET и POST;
- что такое request и response;
- что такое форма HTML;
- что такое redirect;
- что такое session;
- что такое status code.

### Как это видно в проекте

GET открывает страницу:

```python
@app.route("/items")
def item_page():
    ...
```

POST изменяет данные:

```python
@app.route("/delete_stock/<int:stock_id>", methods=["POST"])
def delete_stock(stock_id):
    ...
```

Форма отправляет POST:

```html
<form method="POST" action="/stock">
```

### Практика

Нарисуй таблицу:

| Действие | URL | Метод |
|---|---|---|
| открыть список товаров | `/items` | GET |
| добавить товар | `/add_item` | POST |
| удалить складскую запись | `/delete_stock/1` | POST |

### Где читать

- MDN HTTP overview: https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview
- MDN HTML forms: https://developer.mozilla.org/en-US/docs/Learn/Forms

## Уровень 3. Flask

### Что изучить

- `Flask(__name__)`;
- `@app.route`;
- `render_template`;
- `request.form`;
- `redirect`;
- `session`;
- `flash`;
- `send_file`;
- структура Flask-проекта.

### Как это видно в проекте

Пример маршрута:

```python
@app.route("/stock", methods=["GET", "POST"])
def stock_page():
    if "user" not in session:
        return redirect("/")
```

Это типичный Flask route:

1. URL привязан к функции.
2. Функция проверяет авторизацию.
3. Функция читает/меняет данные.
4. Функция возвращает HTML или redirect.

### Практика

Создай мини-проект `tasks_app`:

- `/tasks` список задач;
- `/add_task` добавление;
- `/delete_task/<id>` удаление;
- данные сначала храни в обычном списке Python.

### Где читать

- Flask Quickstart: https://flask.palletsprojects.com/en/stable/quickstart/
- Flask API: https://flask.palletsprojects.com/

## Уровень 4. Jinja2 и HTML templates

### Что изучить

- `{% extends %}`;
- `{% block content %}`;
- `{% for item in items %}`;
- `{% if condition %}`;
- `{{ variable }}`;
- фильтры вроде `|lower`, `|tojson`;
- почему `group["items"]` иногда лучше, чем `group.items`.

### Как это видно в проекте

Передача данных:

```python
return render_template("items.html", grouped_items=grouped_items)
```

Использование в шаблоне:

```jinja2
{% for group in grouped_items %}
    {{ group.category_name }}
    {% for item in group["items"] %}
        {{ item.name }}
    {% endfor %}
{% endfor %}
```

### Практика

Сделай шаблон, который получает список клиентов и группирует их по городам.

### Где читать

- Jinja documentation: https://jinja.palletsprojects.com/
- Template designer docs: https://jinja.palletsprojects.com/en/stable/templates/

## Уровень 5. SQL и PostgreSQL

### Что изучить

- таблицы;
- первичный ключ;
- внешний ключ;
- `SELECT`;
- `INSERT`;
- `UPDATE`;
- `DELETE`;
- `WHERE`;
- `JOIN`;
- `COUNT`;
- `ALTER TABLE`;
- типы данных: `INTEGER`, `VARCHAR`, `FLOAT`, `BOOLEAN`, `TIMESTAMP`.

### Как это видно в проекте

Модель:

```python
category_id = db.Column(
    db.Integer,
    db.ForeignKey("categories.id"),
    nullable=False
)
```

Это в SQL означает: у товара есть ссылка на категорию.

### Практика

В PostgreSQL создай вручную:

- таблицу `category`;
- таблицу `product`;
- связь через `category_id`;
- запрос `JOIN`, который показывает товар и название категории.

### Где читать

- PostgreSQL Tutorial: https://www.postgresql.org/docs/current/tutorial.html
- PostgreSQL SQL Commands: https://www.postgresql.org/docs/current/sql-commands.html

## Уровень 6. SQLAlchemy ORM

### Что изучить

- что такое ORM;
- модель как Python-класс;
- `db.Column`;
- `db.ForeignKey`;
- `db.relationship`;
- `query.all()`;
- `query.get_or_404()`;
- `filter_by`;
- `order_by`;
- `joinedload`;
- `db.session.add`;
- `db.session.delete`;
- `db.session.commit`.

### Как это видно в проекте

Создание записи:

```python
stock_item = Stock(product_id=product_id, quantity=quantity)
db.session.add(stock_item)
db.session.commit()
```

Чтение:

```python
stock_items = Stock.query.all()
```

Удаление:

```python
stock_item = Stock.query.get_or_404(stock_id)
db.session.delete(stock_item)
db.session.commit()
```

### Практика

Сделай отдельный учебный проект `library_app`:

- `Author`;
- `Book`;
- связь один-ко-многим;
- CRUD для книг;
- фильтр книг по автору.

### Где читать

- SQLAlchemy ORM Quick Start: https://docs.sqlalchemy.org/en/21/orm/quickstart.html
- SQLAlchemy ORM docs: https://docs.sqlalchemy.org/en/14/orm/index.html
- Flask-SQLAlchemy docs: https://flask-sqlalchemy.palletsprojects.com/

## Уровень 7. CRUD-паттерны

### Что изучить

CRUD означает:

- Create: создать;
- Read: прочитать;
- Update: изменить;
- Delete: удалить.

### Типовой CRUD flow

```mermaid
flowchart LR
    A["HTML form"] --> B["POST route"]
    B --> C["request.form"]
    C --> D["SQLAlchemy model"]
    D --> E["db.session.commit"]
    E --> F["redirect"]
```

### Практика

Для любой сущности делай таблицу:

| Операция | URL | Метод | Шаблон |
|---|---|---|---|
| список | `/items` | GET | `items.html` |
| добавление | `/add_item` | GET/POST | `add_item.html` |
| редактирование | `/edit_item` | POST | `edit_item.html` |
| сохранение | `/update_item` | POST | redirect |
| удаление | `/delete_item` | POST | redirect |

## Уровень 8. Миграции базы данных

### Почему это важно

Сейчас в проекте есть ручные изменения таблиц через:

```python
ALTER TABLE commercial_offer
ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
```

Это работает, но для профессионального проекта лучше использовать миграции.

### Что изучить

- что такое миграция;
- зачем нужен Alembic;
- `flask db init`;
- `flask db migrate`;
- `flask db upgrade`;
- как применять миграции на Render.

### Практика

В отдельной ветке Git:

1. Настрой Flask-Migrate.
2. Создай миграцию для новой колонки.
3. Примени ее локально.
4. Посмотри, какой SQL сгенерировался.

### Где читать

- Flask-Migrate docs: https://flask-migrate.readthedocs.io/
- Alembic docs: https://alembic.sqlalchemy.org/

## Уровень 9. Безопасность

### Что изучить

- нельзя хранить пароли открытым текстом;
- нельзя хранить строку подключения к базе в Git;
- нужен `SECRET_KEY` из переменной окружения;
- CSRF-защита для POST-форм;
- права пользователей;
- валидация данных формы.

### Что улучшить в текущем проекте

1. Вынести `DATABASE_URL`:

```python
import os
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
```

2. Вынести `SECRET_KEY`:

```python
app.secret_key = os.environ.get("SECRET_KEY")
```

3. Хешировать пароли:

```python
from werkzeug.security import generate_password_hash, check_password_hash
```

### Где читать

- Flask security considerations: https://flask.palletsprojects.com/en/stable/web-security/
- Werkzeug password hashing: https://werkzeug.palletsprojects.com/en/stable/utils/

## Уровень 10. Frontend basics

### Что изучить

- базовая HTML-структура;
- формы;
- таблицы;
- CSS Flexbox;
- CSS Grid;
- `position: fixed`;
- простые DOM-операции в JavaScript;
- `addEventListener`;
- `dataset`;
- `querySelectorAll`.

### Как это видно в проекте

В `/chose_item` поиск работает так:

```javascript
const itemRows = document.querySelectorAll(".item-row");
itemSearch.addEventListener("input", function () {
    ...
});
```

Это базовый frontend-паттерн: не обращаться к серверу, если можно быстро отфильтровать уже загруженную таблицу.

### Где читать

- MDN HTML: https://developer.mozilla.org/en-US/docs/Web/HTML
- MDN CSS: https://developer.mozilla.org/en-US/docs/Web/CSS
- MDN JavaScript: https://developer.mozilla.org/en-US/docs/Web/JavaScript

## Уровень 11. Excel-экспорт

### Что изучить

- `openpyxl.Workbook`;
- активный лист `wb.active`;
- запись в ячейки;
- стили;
- ширина колонок;
- `BytesIO`;
- `send_file`.

### Практика

Сделай отдельный route:

```text
/export_stock_excel
```

Он должен экспортировать склад:

- товар;
- цена;
- единица;
- количество;
- сумма.

### Где читать

- openpyxl docs: https://openpyxl.readthedocs.io/
- Flask send_file: https://flask.palletsprojects.com/en/stable/api/

## Уровень 12. Git и GitHub

### Что изучить

- `git status`;
- `git add`;
- `git commit`;
- `git push`;
- `git pull`;
- `.gitignore`;
- ветки;
- pull request;
- как не коммитить `env/` и `__pycache__/`.

### Практика

Каждую доработку делать по циклу:

```bash
git status
git add .
git commit -m "Add category management"
git push
```

### Где читать

- Pro Git book: https://git-scm.com/book/en/v2
- Git reference: https://git-scm.com/docs

## Уровень 13. Deploy на Render

### Что изучить

- что такое web service;
- что такое build command;
- что такое start command;
- `Procfile`;
- Environment Variables;
- PostgreSQL на Render;
- Logs;
- Manual Deploy;
- Auto Deploy.

### Что важно для твоего проекта

Render запускает:

```text
web: gunicorn app:app
```

Зависимости берет из:

```text
requirements.txt
```

### Где читать

- Deploy Flask on Render: https://render.com/docs/deploy-flask/
- Render PostgreSQL: https://render.com/docs/postgresql
- Render first deploy: https://render.com/docs/your-first-deploy

## Уровень 14. Архитектура и рефакторинг

### Что изучить

- почему большой `app.py` становится сложным;
- Blueprints во Flask;
- разделение routes по файлам;
- сервисный слой;
- конфигурации;
- фабрика приложения `create_app`;
- тестирование бизнес-логики отдельно от HTML.

### Следующая структура проекта

```text
app/
  __init__.py
  models.py
  routes/
    auth.py
    products.py
    categories.py
    stock.py
    offers.py
    operations.py
  services/
    stock_service.py
    excel_service.py
  templates/
  static/
config.py
run.py
```

### Практика

В новом проекте сразу используй Blueprints:

```python
products_bp = Blueprint("products", __name__)
```

И подключай их в `create_app`.

### Где читать

- Flask Blueprints: https://flask.palletsprojects.com/en/stable/blueprints/
- Flask Application Factories: https://flask.palletsprojects.com/en/stable/patterns/appfactories/

## Контрольные проекты

### Проект 1. Mini Warehouse

Сделай отдельный маленький проект:

- товары;
- категории;
- склад;
- приход/расход;
- экспорт склада в Excel.

Цель: закрепить `Product`, `Category`, `Stock`.

### Проект 2. Simple CRM

- клиенты;
- сделки;
- статусы сделок;
- фильтры;
- отчет.

Цель: закрепить CRUD и фильтрацию.

### Проект 3. Service Orders

- заявки;
- работы;
- материалы;
- списание материалов;
- печать заказа.

Цель: закрепить бизнес-логику и связи таблиц.

## Чеклист готовности к следующему проекту

Ты готов начинать следующий проект, когда можешь без подсказок:

- создать Flask-приложение;
- подключить PostgreSQL;
- описать 3-5 моделей SQLAlchemy;
- сделать CRUD для модели;
- сделать HTML-формы;
- использовать `GET` и `POST` правильно;
- сделать фильтр через query string;
- сделать простую связь один-ко-многим;
- сделать миграцию;
- спрятать секреты в `.env` или переменных окружения;
- задеплоить проект на Render.

