# CC CRM: полная документация проекта

Документация описывает мини-CRM проект на Flask, PostgreSQL и SQLAlchemy. Она написана как учебный материал: не только что есть в проекте, но и зачем это сделано, как данные проходят через приложение, где находятся ключевые части кода и что улучшить дальше.

## 1. Назначение проекта

Проект `CC CRM` помогает вести:

- учет денежных операций;
- справочник продукции;
- категории продукции;
- складские остатки;
- коммерческие предложения;
- позиции коммерческих предложений;
- экспорт коммерческого предложения в Excel;
- списание товара со склада при оплате КП.

Главная бизнес-идея:

```text
Product хранит карточку товара.
Stock хранит количество товара на складе.
CommercialOffer хранит шапку КП.
CommercialOfferItem хранит строки КП.

Если КП становится "Оплачено", товар списывается со склада.
Если товара на складе нет, списание пропускается: это считается прямой закупкой/перепродажей.
```

## 2. Технологический стек

- Python: основной язык проекта.
- Flask: веб-фреймворк, маршруты и HTML-страницы.
- Flask-SQLAlchemy: интеграция SQLAlchemy с Flask.
- PostgreSQL: основная база данных.
- Jinja2: шаблонизатор HTML.
- openpyxl: создание Excel-файлов.
- gunicorn: запуск приложения на Render.
- Render: деплой веб-приложения.

Файл зависимостей: `requirements.txt`.

Файл запуска на Render: `Procfile`.

```Procfile
web: gunicorn app:app
```

Это означает: Render запускает WSGI-сервер `gunicorn`, берет файл `app.py`, а внутри него объект Flask-приложения `app`.

## 3. Структура проекта

```text
cc_CRM/
  app.py
  models.py
  requirements.txt
  Procfile
  static/
    pencil.png
    recycle.png
    style.css
  templates/
    base.html
    index.html
    list.html
    add.html
    edit.html
    report.html
    items.html
    add_item.html
    edit_item.html
    add_categories.html
    stock.html
    chose_item.html
    new_offer.html
    offers.html
```

### Главные файлы

`app.py`

Хранит конфигурацию Flask, подключение к БД, все маршруты и бизнес-логику.

`models.py`

Хранит SQLAlchemy-модели: таблицы базы данных и связи между ними.

`templates/`

HTML-страницы проекта. Flask вызывает `render_template(...)`, чтобы отдать пользователю нужную страницу.

`static/`

Статические файлы: CSS, картинки, иконки.

## 4. Общая архитектура

```mermaid
flowchart TD
    User["Пользователь в браузере"]
    Flask["Flask app.py"]
    Templates["Jinja2 templates"]
    DB["PostgreSQL database"]
    Excel["Excel file via openpyxl"]

    User -->|"GET/POST запрос"| Flask
    Flask -->|"SQLAlchemy queries"| DB
    DB -->|"данные моделей"| Flask
    Flask -->|"render_template"| Templates
    Templates -->|"HTML"| User
    Flask -->|"send_file"| Excel
    Excel -->|"скачивание .xlsx"| User
```

Почти каждая страница работает по схеме:

1. Пользователь открывает URL.
2. Flask проверяет авторизацию через `session`.
3. Flask читает или изменяет данные в PostgreSQL.
4. Flask возвращает HTML-шаблон.
5. Jinja подставляет данные в HTML.

## 5. Модели базы данных

Все модели находятся в `models.py`.

### User

Таблица: `users`

Хранит пользователей для входа.

Поля:

- `id`: первичный ключ;
- `username`: логин;
- `password`: пароль.

Сейчас пароли хранятся обычным текстом. Для учебного проекта это понятно, но для реального использования надо перейти на хеширование паролей через `werkzeug.security`.

### Operation

Таблица: `operations`

Хранит денежные операции.

Поля:

- `id`;
- `amount`: сумма;
- `op_type`: тип операции, например `income` или `expense`;
- `description`: описание;
- `date`: дата;
- `user`: кто внес операцию.

Эта часть отвечает за старый блок учета денег: ввод операций, список, редактирование, отчет.

### Category

Таблица: `categories`

Хранит категории продукции.

Поля:

- `id`;
- `category_name`.

Связь:

```python
products = db.relationship("Product", backref="category", lazy=True)
```

Это значит: у одной категории может быть много товаров. У товара можно обращаться к категории через `item.category`.

### Product

Таблица: `product`

Хранит справочник продукции.

Поля:

- `id`;
- `name`: наименование;
- `price`: цена;
- `unit`: единица измерения;
- `category_id`: ссылка на категорию.

Важно: `Product` не означает, что товар есть на складе. Это только карточка товара.

### Stock

Таблица: `stock`

Хранит складские остатки.

Поля:

- `id`;
- `quantity`: количество на складе;
- `product_id`: ссылка на товар.

Связь:

```python
product = db.relationship("Product", backref="stock_items")
```

Через `stock.product.name`, `stock.product.price`, `stock.product.unit` страница склада получает данные из основной карточки товара.

### CommercialOffer

Таблица: `commercial_offer`

Хранит шапку коммерческого предложения.

Поля:

- `id`;
- `client`: клиент;
- `created_at`: дата создания;
- `status`: статус, например `new` или `paid`;
- `stock_deducted`: было ли уже списание склада по этому КП.

`stock_deducted` защищает от повторного списания. Если пользователь несколько раз переключит статус, склад не должен списываться бесконечно.

### CommercialOfferItem

Хранит позиции коммерческого предложения.

Поля:

- `id`;
- `quantity`: количество;
- `offer_id`: ссылка на КП;
- `product_id`: ссылка на товар.

Связи:

```python
product = db.relationship("Product", backref="offer_items")
offer = db.relationship("CommercialOffer", backref="items")
```

Это позволяет:

- от позиции КП получить товар: `item.product`;
- от КП получить все позиции: `offer.items`.

## 6. ER-диаграмма базы данных

```mermaid
erDiagram
    User {
        int id PK
        string username
        string password
    }

    Operation {
        int id PK
        float amount
        string op_type
        string description
        string date
        string user
    }

    Category {
        int id PK
        string category_name
    }

    Product {
        int id PK
        string name
        float price
        string unit
        int category_id FK
    }

    Stock {
        int id PK
        float quantity
        int product_id FK
    }

    CommercialOffer {
        int id PK
        string client
        datetime created_at
        string status
        boolean stock_deducted
    }

    CommercialOfferItem {
        int id PK
        float quantity
        int offer_id FK
        int product_id FK
    }

    Category ||--o{ Product : contains
    Product ||--o{ Stock : has_stock
    Product ||--o{ CommercialOfferItem : used_in
    CommercialOffer ||--o{ CommercialOfferItem : contains
```

## 7. Авторизация

Маршруты почти везде проверяют:

```python
if "user" not in session:
    return redirect("/")
```

Это значит:

- если пользователь вошел, в `session["user"]` хранится логин;
- если пользователь не вошел, его возвращает на страницу входа.

Вход происходит в `/`.

Выход:

```python
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")
```

`session.clear()` удаляет данные сессии.

## 8. Карта маршрутов

### Авторизация

| URL | Метод | Функция | Назначение |
|---|---|---|---|
| `/` | GET/POST | `login` | Страница входа |
| `/logout` | GET | `logout` | Выход |

### Денежные операции

| URL | Метод | Функция | Назначение |
|---|---|---|---|
| `/list` | GET | `list_page` | Список операций |
| `/add` | GET/POST | `add` | Добавить операцию |
| `/edit` | GET/POST | `edit_opr` | Открыть редактирование операции |
| `/update` | GET/POST | `update_row` | Сохранить изменение операции |
| `/delete` | POST | `delete` | Удалить операцию |
| `/report` | GET/POST | `report` | Отчет по операциям |

### Продукция

| URL | Метод | Функция | Назначение |
|---|---|---|---|
| `/items` | GET/POST | `item_page` | Список товаров, группировка и фильтр по категориям |
| `/add_item` | GET/POST | `add_item` | Добавить товар |
| `/edit_item` | GET/POST | `edit_item` | Открыть редактирование товара |
| `/update_item` | POST | `update_item` | Сохранить изменение товара |
| `/delete_item` | POST | `delete_item` | Удалить товар |

### Категории

| URL | Метод | Функция | Назначение |
|---|---|---|---|
| `/add_category` | GET/POST | `add_category` | Добавить и просмотреть категории |
| `/update_category/<category_id>` | POST | `update_category` | Переименовать категорию |
| `/delete_category/<category_id>` | POST | `delete_category` | Удалить категорию, если нет связанных товаров |

### Склад

| URL | Метод | Функция | Назначение |
|---|---|---|---|
| `/stock` | GET/POST | `stock_page` | Список склада и добавление количества |
| `/delete_stock/<stock_id>` | POST | `delete_stock` | Удалить складскую запись |

### Коммерческие предложения

| URL | Метод | Функция | Назначение |
|---|---|---|---|
| `/new_offer` | GET/POST | `new_offer` | Черновик нового КП |
| `/chose_item` | GET/POST | `chose_item` | Выбор товаров для КП |
| `/finish_offer` | POST | `finish_offer` | Добавить выбранные товары в черновик |
| `/remove_offer_item/<row_id>` | POST | `remove_offer_item` | Удалить строку из черновика КП |
| `/create_offer` | POST | `create_offer` | Сохранить КП в базу |
| `/offers` | GET | `offers_page` | Список КП, просмотр состава, действия |
| `/export_offer_excel/<offer_id>` | GET | `export_offer_excel` | Скачать КП в Excel |
| `/delete_offer/<offer_id>` | POST | `delete_offer` | Удалить КП |
| `/update_offer_status/<offer_id>` | POST | `update_offer_status` | Переключить статус КП и списать склад |

## 9. Денежные операции

Денежные операции работают через модель `Operation`.

### Добавление операции

Маршрут `/add`:

1. Проверяет авторизацию.
2. Берет данные из формы:
   - `amount`;
   - `op_type`;
   - `description`;
   - `date`.
3. Определяет пользователя по `session["user"]`.
4. Создает объект `Operation`.
5. Сохраняет через `db.session.add(...)` и `db.session.commit()`.

Типичный паттерн сохранения:

```python
obj = Model(...)
db.session.add(obj)
db.session.commit()
```

### Отчет

Маршрут `/report`:

- если форма отправлена, фильтрует операции по датам;
- отдельно считает общий приход и расход по всем операциям.

## 10. Продукция и категории

### Страница `/items`

Эта страница показывает товары.

В текущей версии она умеет:

- выводить товары;
- группировать товары по категориям;
- фильтровать товары по выбранной категории;
- открывать добавление, редактирование и удаление товаров;
- переходить к КП, складу и категориям.

Ключевая идея группировки:

```python
grouped_items = [
    {
        "category_id": 1,
        "category_name": "Кабель",
        "items": [...]
    },
    {
        "category_id": 2,
        "category_name": "Оборудование",
        "items": [...]
    }
]
```

Шаблон сначала идет по категориям, потом по товарам внутри категории:

```jinja2
{% for group in grouped_items %}
    {{ group.category_name }}

    {% for item in group["items"] %}
        {{ item.name }}
    {% endfor %}
{% endfor %}
```

Важно: используется `group["items"]`, а не `group.items`, потому что у Python-словаря уже есть метод `.items()`.

### Страница категорий

`/add_category` теперь выполняет две роли:

- добавляет новую категорию;
- показывает список существующих категорий.

Редактирование идет через:

```text
POST /update_category/<category_id>
```

Удаление:

```text
POST /delete_category/<category_id>
```

Перед удалением проверяется:

```python
products_count = Product.query.filter_by(category_id=category.id).count()
```

Если товары есть, категория не удаляется. Это правильно, потому что у товара `category_id` обязательный.

## 11. Склад

Страница `/stock` отвечает за складские остатки.

### Как добавляется товар на склад

Пользователь выбирает товар из справочника `Product`, вводит количество, отправляет форму.

Дальше код проверяет:

- если складская запись уже есть, количество прибавляется;
- если записи нет, создается новая строка в `Stock`.

Логика:

```python
stock_item = Stock.query.filter_by(product_id=product_id).first()

if stock_item:
    stock_item.quantity += quantity
else:
    stock_item = Stock(product_id=product_id, quantity=quantity)
    db.session.add(stock_item)

db.session.commit()
```

### Что показывает склад

Таблица склада показывает:

- наименование товара;
- цену;
- единицу измерения;
- количество;
- сумму;
- кнопку удаления.

Сумма считается прямо в шаблоне:

```jinja2
{{ stock.product.price * stock.quantity }}
```

### Нулевые позиции

Если количество товара равно `0`, строка подсвечивается красным:

```jinja2
<tr class="{% if stock.quantity == 0 %}zero-stock{% endif %}">
```

Это визуально показывает, что товар есть в складском списке, но остаток нулевой.

### Удаление складской записи

Удаление идет через:

```text
POST /delete_stock/<stock_id>
```

Удаляется только запись склада, товар из справочника `Product` не удаляется.

## 12. Коммерческие предложения

Коммерческие предложения состоят из двух частей:

- `CommercialOffer`: шапка КП;
- `CommercialOfferItem`: позиции КП.

### Общий сценарий создания КП

```mermaid
sequenceDiagram
    participant User as Пользователь
    participant NewOffer as /new_offer
    participant ChoseItem as /chose_item
    participant Session as session["offer_items"]
    participant DB as PostgreSQL

    User->>NewOffer: Открывает новое КП
    NewOffer-->>User: Форма клиента и текущие товары
    User->>ChoseItem: Добавить товар
    ChoseItem-->>User: Список товаров
    User->>ChoseItem: Вводит количества и нажимает Готово
    ChoseItem->>Session: finish_offer добавляет строки
    Session-->>NewOffer: Возврат в черновик КП
    User->>NewOffer: Сохранить КП
    NewOffer->>DB: create_offer сохраняет КП и позиции
```

### Почему используется `row_id`

Раньше выбранные товары хранились как словарь:

```python
{"5": 2}
```

Это неудобно, потому что товар с `id=5` нельзя добавить второй раз отдельной строкой: значение перезаписывается.

Сейчас используется список:

```python
[
    {"row_id": "...", "product_id": 5, "qty": 2},
    {"row_id": "...", "product_id": 5, "qty": 10}
]
```

`row_id` создается через:

```python
uuid4().hex
```

Это позволяет добавлять один и тот же товар несколько раз отдельными позициями.

### Активный поиск в `/chose_item`

На странице выбора товара есть поле поиска. Оно работает на JavaScript без перезагрузки.

Каждая строка получает:

```html
data-item-name="{{ item.name|lower }}"
```

При вводе текста JavaScript скрывает строки, где название не содержит введенный текст.

## 13. Просмотр КП

Страница `/offers` показывает список КП слева, шапку выбранного КП сверху и состав КП справа/снизу.

Данные для JavaScript формируются в `offers_data`.

Пример структуры:

```python
offers_data = {
    1: {
        "id": 1,
        "client": "Компания",
        "created_at": "26.05.2026",
        "status": "Оплачено",
        "status_code": "paid",
        "items": [...]
    }
}
```

В шаблоне это передается в JS:

```jinja2
const offersData = {{ offers_data | tojson }};
```

Почему `tojson` важен:

- превращает Python-словарь в корректный JavaScript-объект;
- безопасно экранирует строки;
- позволяет использовать данные без дополнительных запросов к серверу.

## 14. Статус КП и списание склада

Статусы:

- `new`: не оплачено;
- `paid`: оплачено.

Кнопка изменения статуса отправляет POST-запрос:

```text
POST /update_offer_status/<offer_id>
```

Если КП становится оплаченным:

1. Статус меняется на `paid`.
2. Проверяется `stock_deducted`.
3. Если склад еще не списывался, вызывается `deduct_stock_for_offer(offer)`.
4. `stock_deducted` становится `True`.

```mermaid
flowchart TD
    A["Пользователь нажал: Отметить оплаченным"]
    B["update_offer_status"]
    C{"offer.status == paid?"}
    D["status = new"]
    E["status = paid"]
    F{"stock_deducted == False?"}
    G["deduct_stock_for_offer"]
    H["stock_deducted = True"]
    I["db.session.commit"]

    A --> B
    B --> C
    C -->|Да| D --> I
    C -->|Нет| E --> F
    F -->|Да| G --> H --> I
    F -->|Нет| I
```

### Списание склада

Функция:

```python
def deduct_stock_for_offer(offer):
    offer_items = CommercialOfferItem.query.filter_by(
        offer_id=offer.id
    ).all()

    for item in offer_items:
        stock_item = Stock.query.filter_by(
            product_id=item.product_id
        ).first()

        if not stock_item:
            continue

        stock_item.quantity -= item.quantity
```

Если товара нет на складе, код делает `continue`. Это покрывает бизнес-сценарий прямой закупки и перепродажи.

## 15. Экспорт КП в Excel

Маршрут:

```text
GET /export_offer_excel/<offer_id>
```

Используется библиотека `openpyxl`.

Что делает экспорт:

1. Находит КП.
2. Находит позиции КП.
3. Находит товары по `product_id`.
4. Создает workbook.
5. Заполняет заголовок:
   - номер КП;
   - клиент;
   - статус;
   - дата.
6. Заполняет таблицу товаров.
7. Считает итог.
8. Отдает файл через `send_file`.

Фрагмент логики:

```python
file_stream = BytesIO()
wb.save(file_stream)
file_stream.seek(0)

return send_file(
    file_stream,
    as_attachment=True,
    download_name=file_name,
    mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)
```

`BytesIO` используется, чтобы не сохранять Excel-файл на диск. Файл создается в памяти и сразу отправляется пользователю.

## 16. Шаблоны HTML

### `base.html`

Базовый шаблон. В нем навигация и место для контента:

```jinja2
{% block content %}{% endblock %}
```

Другие страницы наследуются от него:

```jinja2
{% extends 'base.html' %}
```

### `items.html`

Список продукции:

- действия;
- фильтр по категориям;
- группировка товаров;
- кнопки редактирования и удаления.

### `add_categories.html`

Управление категориями:

- добавить;
- изменить;
- удалить.

### `stock.html`

Склад:

- добавить товар на склад;
- увидеть цену, единицу измерения, количество, сумму;
- подсветить нулевой остаток;
- удалить складскую запись.

### `chose_item.html`

Выбор товаров для КП:

- активный поиск товара;
- ввод количества;
- закрепленная кнопка `Готово`.

### `new_offer.html`

Черновик КП:

- клиент;
- статус;
- выбранные товары;
- итоговая сумма;
- сохранение КП.

### `offers.html`

Просмотр КП:

- список КП;
- подсветка оплаченных;
- шапка выбранного КП;
- таблица позиций;
- кнопки:
  - Excel;
  - изменить статус;
  - удалить КП.

## 17. Как запустить проект локально

Из папки проекта:

```powershell
env\Scripts\activate
```

Запуск:

```powershell
python app.py
```

Или полным путем:

```powershell
& c:\Users\Maksat\Documents\Erunda_Vsyakaya\cc_CRM\env\Scripts\python.exe c:/Users/Maksat/Documents/Erunda_Vsyakaya/cc_CRM/app.py
```

Открыть:

```text
http://127.0.0.1:5000
```

Проверить синтаксис:

```powershell
env\Scripts\python.exe -m py_compile app.py models.py
```

Если команда ничего не вывела, значит синтаксических ошибок нет.

## 18. Как работать с Git

Проверить изменения:

```bash
git status
```

Добавить изменения:

```bash
git add .
```

Создать коммит:

```bash
git commit -m "Update CRM documentation"
```

Отправить на GitHub:

```bash
git push
```

После `git push`, если Render подключен к GitHub и включен Auto Deploy, Render сам начнет новый deploy.

## 19. Деплой на Render

Render использует:

```text
Procfile
requirements.txt
app.py
```

Основная команда запуска:

```text
web: gunicorn app:app
```

После пуша на GitHub:

1. Render видит новый commit.
2. Устанавливает зависимости из `requirements.txt`.
3. Запускает `gunicorn app:app`.
4. Приложение становится доступно по Render URL.

Если Auto Deploy выключен:

1. Открыть Render Dashboard.
2. Выбрать Web Service.
3. Нажать `Manual Deploy`.
4. Выбрать `Deploy latest commit`.

## 20. Важные технические замечания

### 1. Строка подключения к базе

Сейчас строка PostgreSQL находится прямо в `app.py`.

Для продакшена лучше использовать переменную окружения:

```python
import os

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
```

А в Render добавить `DATABASE_URL` в Environment Variables.

Почему это важно:

- пароль не должен храниться в Git;
- проще менять базу;
- безопаснее для деплоя.

### 2. Пароли пользователей

Сейчас пароль сравнивается напрямую:

```python
if user and user.password == password:
```

Лучше использовать:

- `generate_password_hash`;
- `check_password_hash`.

### 3. Миграции базы

В проекте установлен `Flask-Migrate`, но полноценные миграции пока не настроены.

Сейчас для некоторых колонок используется временный подход:

```python
ALTER TABLE commercial_offer
ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
```

Для следующего уровня лучше настроить миграции:

```bash
flask db init
flask db migrate -m "Add created_at"
flask db upgrade
```

### 4. Разделение кода

Сейчас весь backend лежит в одном `app.py`.

Для роста проекта можно разделить:

```text
app/
  __init__.py
  routes/
    auth.py
    operations.py
    products.py
    stock.py
    offers.py
  models.py
  services/
    stock_service.py
    excel_service.py
```

Так проект будет легче поддерживать.

## 21. Рекомендуемые улучшения

1. Вынести `DATABASE_URL` и `SECRET_KEY` в переменные окружения.
2. Добавить хеширование паролей.
3. Настроить Flask-Migrate.
4. Добавить роли пользователей.
5. Добавить историю движения склада:
   - приход;
   - списание;
   - ручная корректировка;
   - отмена списания.
6. Добавить статусы КП:
   - черновик;
   - отправлено;
   - оплачено;
   - отменено.
7. Добавить поиск и фильтры на `/offers`.
8. Добавить печатную PDF-форму КП.
9. Добавить тесты.
10. Разделить `app.py` на модули.

## 22. Как читать этот проект для обучения

Лучший порядок изучения:

1. `models.py`: понять таблицы и связи.
2. `app.py`: найти route и посмотреть, что он делает.
3. Соответствующий шаблон в `templates/`.
4. Проверить форму: какие `name="..."` отправляются.
5. Вернуться в `app.py` и посмотреть `request.form.get(...)`.
6. Найти, где происходит `db.session.add(...)`, `delete(...)`, `commit()`.

Например, чтобы понять добавление товара:

```text
templates/add_item.html
  -> form fields
app.py /add_item
  -> request.form.get(...)
models.py Product
  -> поля таблицы
db.session.add(itm)
db.session.commit()
```

## 23. Ключевая мысль проекта

Этот проект уже содержит настоящую связку CRM-логики:

```text
Справочник товаров
  -> склад
  -> коммерческое предложение
  -> оплата
  -> автоматическое списание
  -> Excel-документ
```

Это хороший фундамент. Следующий профессиональный шаг не добавлять все в один файл, а постепенно выделять сервисы, миграции и более строгие правила данных.

