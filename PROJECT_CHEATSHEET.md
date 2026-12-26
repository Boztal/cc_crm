# Шпаргалка для Flask + PostgreSQL + SQLAlchemy проектов

Эта шпаргалка создана на основе проекта `CC CRM`. Ее можно использовать как быстрый справочник при создании следующих проектов.

## 1. Быстрый старт проекта

### Создать папку

```powershell
mkdir my_project
cd my_project
```

### Создать виртуальное окружение

```powershell
python -m venv env
```

### Активировать окружение

```powershell
env\Scripts\activate
```

### Установить зависимости

```powershell
pip install Flask Flask-SQLAlchemy psycopg2-binary python-dotenv openpyxl gunicorn
```

### Сохранить зависимости

```powershell
pip freeze > requirements.txt
```

## 2. Базовая структура проекта

```text
my_project/
  app.py
  models.py
  requirements.txt
  Procfile
  .gitignore
  templates/
    base.html
    index.html
  static/
    style.css
```

Для проекта побольше:

```text
my_project/
  app/
    __init__.py
    models.py
    routes/
      auth.py
      products.py
      stock.py
    services/
      excel_service.py
  templates/
  static/
  config.py
  run.py
```

## 3. `.gitignore`

```gitignore
env/
__pycache__/
*.pyc
.env
*.sqlite3
instance/
```

## 4. Минимальный Flask app

```python
from flask import Flask, render_template

app = Flask(__name__)

@app.route("/")
def index():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True)
```

Запуск:

```powershell
python app.py
```

## 5. Подключение SQLAlchemy

### `models.py`

```python
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
```

### `app.py`

```python
from flask import Flask
from models import db

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql://USER:PASSWORD@HOST/DATABASE"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

with app.app_context():
    db.create_all()
```

## 6. Безопасная конфигурация через переменные окружения

Лучше не писать пароль от БД прямо в `app.py`.

```python
import os

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
app.secret_key = os.environ.get("SECRET_KEY")
```

На Render эти значения добавляются в `Environment Variables`.

## 7. Типовая модель

```python
class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    price = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), nullable=False)

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id"),
        nullable=False
    )

    category = db.relationship("Category", backref="products")
```

## 8. CRUD: Create

### HTML form

```html
<form method="POST" action="/add_product">
    <input type="text" name="name" required>
    <input type="number" step="0.01" name="price" required>
    <button type="submit">Сохранить</button>
</form>
```

### Flask route

```python
@app.route("/add_product", methods=["GET", "POST"])
def add_product():
    if request.method == "POST":
        name = request.form.get("name")
        price = float(request.form.get("price"))

        product = Product(name=name, price=price)

        db.session.add(product)
        db.session.commit()

        return redirect("/products")

    return render_template("add_product.html")
```

## 9. CRUD: Read

```python
@app.route("/products")
def products_page():
    products = Product.query.all()
    return render_template("products.html", products=products)
```

```jinja2
{% for product in products %}
    <p>{{ product.name }} - {{ product.price }}</p>
{% endfor %}
```

## 10. CRUD: Update

### Открыть форму редактирования

```python
@app.route("/edit_product/<int:product_id>")
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template("edit_product.html", product=product)
```

### Сохранить изменения

```python
@app.route("/update_product/<int:product_id>", methods=["POST"])
def update_product(product_id):
    product = Product.query.get_or_404(product_id)

    product.name = request.form.get("name")
    product.price = float(request.form.get("price"))

    db.session.commit()

    return redirect("/products")
```

## 11. CRUD: Delete

```python
@app.route("/delete_product/<int:product_id>", methods=["POST"])
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)

    db.session.delete(product)
    db.session.commit()

    return redirect("/products")
```

HTML:

```html
<form method="POST" action="/delete_product/{{ product.id }}"
      onsubmit="return confirm('Удалить запись?')">
    <button type="submit">Удалить</button>
</form>
```

## 12. Проверка авторизации

```python
if "user" not in session:
    return redirect("/")
```

Вход:

```python
session["user"] = user.username
```

Выход:

```python
session.clear()
```

## 13. Jinja: базовые конструкции

### Наследование

```jinja2
{% extends 'base.html' %}

{% block content %}
    <h1>Страница</h1>
{% endblock %}
```

### Цикл

```jinja2
{% for item in items %}
    {{ item.name }}
{% endfor %}
```

### Условие

```jinja2
{% if item.quantity == 0 %}
    Нет на складе
{% endif %}
```

### Безопасная передача Python-данных в JS

```jinja2
<script>
const data = {{ data | tojson }};
</script>
```

## 14. Фильтр через query string

URL:

```text
/items?category_id=3
```

Flask:

```python
selected_category_id = request.args.get("category_id", type=int)

query = Product.query

if selected_category_id:
    query = query.filter(Product.category_id == selected_category_id)

items = query.all()
```

HTML:

```html
<form method="GET" action="/items">
    <select name="category_id" onchange="this.form.submit()">
        <option value="">Все категории</option>
    </select>
</form>
```

## 15. Группировка данных для шаблона

Python:

```python
grouped_items = []

for item in items:
    if not grouped_items or grouped_items[-1]["category_id"] != item.category_id:
        grouped_items.append({
            "category_id": item.category_id,
            "category_name": item.category.name,
            "items": []
        })

    grouped_items[-1]["items"].append(item)
```

Jinja:

```jinja2
{% for group in grouped_items %}
    <h3>{{ group.category_name }}</h3>

    {% for item in group["items"] %}
        {{ item.name }}
    {% endfor %}
{% endfor %}
```

Важно: `group["items"]`, а не `group.items`.

## 16. Работа со связями

Если есть:

```python
category = db.relationship("Category", backref="products")
```

То можно писать:

```jinja2
{{ product.category.name }}
```

Если есть:

```python
product = db.relationship("Product", backref="stock_items")
```

То можно писать:

```jinja2
{{ stock.product.name }}
{{ stock.product.price }}
{{ stock.product.unit }}
```

## 17. Eager loading через `joinedload`

Когда нужно заранее загрузить связанные данные:

```python
from sqlalchemy.orm import joinedload

offers = CommercialOffer.query.options(
    joinedload(CommercialOffer.items).joinedload(CommercialOfferItem.product)
).all()
```

Это помогает избежать множества дополнительных запросов к базе.

## 18. Сессия для временного черновика

Пример хранения черновика:

```python
offer_items = session.get("offer_items", [])

offer_items.append({
    "row_id": uuid4().hex,
    "product_id": product_id,
    "qty": qty
})

session["offer_items"] = offer_items
session.modified = True
```

Зачем `row_id`:

- один и тот же товар может быть добавлен несколько раз;
- `product_id` может повторяться;
- `row_id` уникален для каждой строки.

## 19. JavaScript быстрый фильтр таблицы

HTML:

```html
<input type="text" id="searchInput">

<tr class="item-row" data-item-name="{{ item.name|lower }}">
```

JS:

```javascript
const searchInput = document.getElementById("searchInput");
const rows = document.querySelectorAll(".item-row");

searchInput.addEventListener("input", function () {
    const query = this.value.trim().toLowerCase();

    rows.forEach(function (row) {
        const name = row.dataset.itemName || "";
        row.style.display = name.includes(query) ? "" : "none";
    });
});
```

## 20. Закрепленная кнопка снизу

```css
body {
    padding-bottom: 84px;
}

.sticky-actions {
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 20;
    display: flex;
    justify-content: flex-end;
    padding: 12px 24px;
    background: rgba(255, 255, 255, 0.94);
    border-top: 1px solid #e5e7eb;
}
```

## 21. Подсветка строк по условию

```jinja2
<tr class="{% if stock.quantity == 0 %}zero-stock{% endif %}">
```

```css
.zero-stock {
    background: #fee2e2;
    color: #991b1b;
}
```

## 22. Excel export через openpyxl

```python
from io import BytesIO
from flask import send_file
from openpyxl import Workbook

@app.route("/export_excel")
def export_excel():
    wb = Workbook()
    ws = wb.active

    ws["A1"] = "Отчет"
    ws.append(["Товар", "Количество", "Сумма"])
    ws.append(["Кабель", 10, 5000])

    file_stream = BytesIO()
    wb.save(file_stream)
    file_stream.seek(0)

    return send_file(
        file_stream,
        as_attachment=True,
        download_name="report.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
```

## 23. Частые ошибки

### `IndentationError`

Причина: неправильные отступы.

Проверка:

```powershell
env\Scripts\python.exe -m py_compile app.py models.py
```

### `AttributeError: object has no attribute`

Причина: поле есть в базе, но нет в модели, или наоборот.

Проверь:

```python
class CommercialOffer(db.Model):
    stock_deducted = db.Column(db.Boolean, default=False)
```

### `Method Not Allowed`

Причина: форма отправляет POST, а route принимает только GET.

Нужно:

```python
@app.route("/stock", methods=["GET", "POST"])
```

### Русский текст стал `РќР°...`

Причина: кодировка файла.

Решение:

- сохранить файл в UTF-8;
- в VS Code: `Save with Encoding -> UTF-8`.

## 24. Git команды

Проверить состояние:

```bash
git status
```

Добавить все изменения:

```bash
git add .
```

Создать коммит:

```bash
git commit -m "Add feature"
```

Отправить:

```bash
git push
```

Посмотреть последний коммит:

```bash
git log -1 --oneline
```

## 25. Render deploy

`Procfile`:

```text
web: gunicorn app:app
```

После коммита:

```bash
git push
```

Если Auto Deploy включен, Render сам обновит проект.

Если нет:

```text
Render Dashboard -> Web Service -> Manual Deploy -> Deploy latest commit
```

## 26. Мини-чеклист перед коммитом

```text
[ ] Страница открывается
[ ] Форма отправляется
[ ] Данные сохраняются в БД
[ ] Удаление работает через POST
[ ] Нет IndentationError
[ ] py_compile проходит
[ ] requirements.txt обновлен
[ ] .env не попал в Git
[ ] __pycache__ не попал в Git
```

Команда проверки:

```powershell
env\Scripts\python.exe -m py_compile app.py models.py
git status
```

## 27. Мини-чеклист новой сущности

Когда добавляешь новую сущность, например `Client`:

```text
[ ] Добавить модель в models.py
[ ] Создать/применить миграцию
[ ] Добавить список: /clients
[ ] Добавить форму создания
[ ] Добавить POST route создания
[ ] Добавить редактирование
[ ] Добавить удаление
[ ] Добавить ссылку в base.html
[ ] Проверить через браузер
[ ] Закоммитить
```

## 28. Шаблон route с авторизацией

```python
@app.route("/example", methods=["GET", "POST"])
def example():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        # обработать форму
        db.session.commit()
        return redirect("/example")

    # загрузить данные
    return render_template("example.html")
```

## 29. Шаблон безопасного удаления

```python
@app.route("/delete_example/<int:item_id>", methods=["POST"])
def delete_example(item_id):
    if "user" not in session:
        return redirect("/")

    item = Example.query.get_or_404(item_id)

    db.session.delete(item)
    db.session.commit()

    return redirect("/examples")
```

HTML:

```html
<form method="POST" action="/delete_example/{{ item.id }}"
      onsubmit="return confirm('Удалить?')">
    <button type="submit">Удалить</button>
</form>
```

## 30. Шаблон защиты от удаления связанных данных

```python
children_count = Product.query.filter_by(category_id=category.id).count()

if children_count > 0:
    flash("Нельзя удалить: есть связанные записи")
    return redirect("/categories")
```

Используй это для категорий, клиентов, проектов и любых справочников, на которые ссылаются другие таблицы.

## 31. Полезные официальные ссылки

- Flask: https://flask.palletsprojects.com/en/stable/quickstart/
- Jinja: https://jinja.palletsprojects.com/en/stable/templates/
- SQLAlchemy ORM: https://docs.sqlalchemy.org/en/21/orm/quickstart.html
- Flask-SQLAlchemy: https://flask-sqlalchemy.palletsprojects.com/
- PostgreSQL: https://www.postgresql.org/docs/current/tutorial.html
- Flask-Migrate: https://flask-migrate.readthedocs.io/
- openpyxl: https://openpyxl.readthedocs.io/
- Git book: https://git-scm.com/book/en/v2
- Render Flask deploy: https://render.com/docs/deploy-flask/
- Render PostgreSQL: https://render.com/docs/postgresql

