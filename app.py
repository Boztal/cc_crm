from flask import Flask, render_template, request, redirect, session, flash as flask_flash, send_file, url_for, jsonify
from datetime import datetime
from models import CommercialOffer, CommercialOfferItem, db, User, Operation, Product, Category, Stock
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.orm import joinedload
import os
import math
from urllib.parse import urlsplit
from translations import KAZAKH, UNITS_KK
from ai_consultant import ai_bp


app = Flask(__name__)
app.register_blueprint(ai_bp)

# ---------------- CONFIG ----------------
database_url = os.environ.get("DATABASE_URL")
secret_key = os.environ.get("SECRET_KEY")

if not database_url:
    raise RuntimeError("DATABASE_URL environment variable is not configured")

if not secret_key:
    raise RuntimeError("SECRET_KEY environment variable is not configured")

# Some hosting providers still return the deprecated postgres:// prefix.
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
engine_options = {
    # Render can close idle PostgreSQL connections. Check a pooled connection
    # before using it and replace it automatically when it is no longer alive.
    "pool_pre_ping": True
}
if database_url.startswith("postgresql://"):
    engine_options.update({
        "pool_recycle": 300,
        "pool_timeout": 30
    })
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = engine_options
app.secret_key = secret_key


def current_language():
    language = session.get("language", "ru")
    return language if language in ("ru", "kk") else "ru"


def translate(message):
    return KAZAKH.get(message, message) if current_language() == "kk" else message


def product_name(product):
    return (product.name_kk or product.name) if current_language() == "kk" else product.name


def category_name(category):
    return (category.category_name_kk or category.category_name) if current_language() == "kk" else category.category_name


def unit_name(unit):
    return UNITS_KK.get(unit, unit) if current_language() == "kk" else unit


def flash(message, *args, **kwargs):
    return flask_flash(translate(message), *args, **kwargs)


@app.context_processor
def language_helpers():
    return {
        "_": translate,
        "language": current_language(),
        "interface_translations": KAZAKH if current_language() == "kk" else {},
        "product_name": product_name,
        "category_name": category_name,
        "unit_name": unit_name,
    }


@app.route("/language/<lang>", methods=["POST"])
def set_language(lang):
    if lang in ("ru", "kk"):
        session["language"] = lang
    target = request.form.get("next", "/")
    parsed = urlsplit(target)
    if not target.startswith("/") or target.startswith("//") or "\\" in target or parsed.scheme or parsed.netloc:
        target = "/"
    return redirect(target)

db.init_app(app)

# ---------------- CREATE TABLES ----------------
with app.app_context():
    db.create_all()

    db.session.execute(text("ALTER TABLE product ADD COLUMN IF NOT EXISTS name_kk VARCHAR(200)"))
    db.session.execute(text("ALTER TABLE categories ADD COLUMN IF NOT EXISTS category_name_kk VARCHAR(200)"))

    db.session.execute(text(
        "ALTER TABLE commercial_offer "
        "ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
    ))
    db.session.execute(text(
        "ALTER TABLE commercial_offer "
        "ADD COLUMN IF NOT EXISTS source VARCHAR(30) DEFAULT 'manager' NOT NULL"
    ))
    db.session.execute(text(
        "ALTER TABLE commercial_offer "
        "ADD COLUMN IF NOT EXISTS contact_name VARCHAR(200)"
    ))
    db.session.execute(text(
        "ALTER TABLE commercial_offer "
        "ADD COLUMN IF NOT EXISTS phone VARCHAR(50)"
    ))
    db.session.execute(text(
        "ALTER TABLE commercial_offer "
        "ADD COLUMN IF NOT EXISTS email VARCHAR(200)"
    ))
    db.session.execute(text(
        "ALTER TABLE commercial_offer "
        "ADD COLUMN IF NOT EXISTS bin_iin VARCHAR(20)"
    ))
    db.session.execute(text(
        "ALTER TABLE commercial_offer "
        "ADD COLUMN IF NOT EXISTS client_comment TEXT"
    ))
    db.session.execute(text(
        "ALTER TABLE commercial_offer "
        "ADD COLUMN IF NOT EXISTS manager_seen BOOLEAN DEFAULT TRUE NOT NULL"
    ))
    db.session.execute(text(
        "ALTER TABLE commercial_offer "
        "ADD COLUMN IF NOT EXISTS access_token VARCHAR(64)"
    ))
    db.session.execute(text(
        "ALTER TABLE commercial_offer_item "
        "ADD COLUMN IF NOT EXISTS product_name VARCHAR(200)"
    ))
    db.session.execute(text(
        "ALTER TABLE commercial_offer_item "
        "ADD COLUMN IF NOT EXISTS unit VARCHAR(20)"
    ))
    db.session.execute(text(
        "ALTER TABLE commercial_offer_item "
        "ADD COLUMN IF NOT EXISTS price DOUBLE PRECISION"
    ))

    db.session.commit()


# ---------------- PUBLIC STOREFRONT ----------------
def get_store_cart():
    cart = session.get("store_cart", {})
    return cart if isinstance(cart, dict) else {}


def get_store_cart_items():
    cart = get_store_cart()
    product_ids = []

    for product_id in cart:
        try:
            product_ids.append(int(product_id))
        except (TypeError, ValueError):
            continue

    products = {}
    if product_ids:
        products = {
            product.id: product
            for product in Product.query.filter(Product.id.in_(product_ids)).all()
        }

    items = []
    grand_total = 0

    for product_id, raw_quantity in cart.items():
        try:
            product = products.get(int(product_id))
            quantity = float(raw_quantity)
        except (TypeError, ValueError):
            continue

        if not product or quantity <= 0:
            continue

        total = float(product.price) * quantity
        grand_total += total
        items.append({
            "product": product,
            "quantity": quantity,
            "total": total
        })

    return items, grand_total


@app.context_processor
def inject_manager_notifications():
    if "user" not in session:
        return {"unseen_offer_count": 0}

    unseen_offer_count = CommercialOffer.query.filter_by(
        source="website",
        manager_seen=False
    ).count()
    return {"unseen_offer_count": unseen_offer_count}


@app.route("/catalog")
def public_catalog():
    search = (request.args.get("q") or "").strip()
    category_id = request.args.get("category_id", type=int)

    product_query = Product.query.options(
        joinedload(Product.category)
    )

    products = product_query.join(Category).order_by(
        Category.category_name,
        Product.name
    ).all()
    product_cards = [
        {"product": product}
        for product in products
    ]
    categories = Category.query.order_by(Category.category_name).all()
    cart_count = len(get_store_cart())

    return render_template(
        "catalog.html",
        product_cards=product_cards,
        categories=categories,
        search=search,
        selected_category_id=category_id,
        cart_count=cart_count
    )


@app.route("/cart")
def public_cart():
    items, grand_total = get_store_cart_items()
    return render_template(
        "cart.html",
        items=items,
        grand_total=grand_total,
        cart_count=len(items)
    )


@app.route("/cart/add", methods=["POST"])
def add_to_public_cart():
    product_id = request.form.get("product_id", type=int)
    quantity = request.form.get("quantity", type=float)
    product = db.session.get(Product, product_id) if product_id else None

    if not product or not quantity or quantity <= 0:
        flash("Выберите товар и укажите корректное количество")
        return redirect("/catalog")

    cart = get_store_cart()
    cart[str(product.id)] = float(cart.get(str(product.id), 0)) + quantity
    session["store_cart"] = cart
    session.modified = True
    flash("Товар добавлен в корзину")
    return redirect("/catalog")


@app.route("/cart/update", methods=["POST"])
def update_public_cart():
    cart = get_store_cart()

    for key, value in request.form.items():
        if not key.startswith("quantity_"):
            continue

        product_id = key.replace("quantity_", "")
        try:
            quantity = float(value)
        except (TypeError, ValueError):
            continue

        if quantity > 0:
            cart[product_id] = quantity
        else:
            cart.pop(product_id, None)

    session["store_cart"] = cart
    session.modified = True
    flash("Корзина обновлена")
    return redirect("/cart")


@app.route("/cart/remove/<int:product_id>", methods=["POST"])
def remove_from_public_cart(product_id):
    cart = get_store_cart()
    cart.pop(str(product_id), None)
    session["store_cart"] = cart
    session.modified = True
    return redirect("/cart")


@app.route("/checkout", methods=["GET", "POST"])
def public_checkout():
    items, grand_total = get_store_cart_items()

    if not items:
        flash("Корзина пуста")
        return redirect("/catalog")

    if request.method == "POST":
        company_name = (request.form.get("company_name") or "").strip()
        contact_name = (request.form.get("contact_name") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        email = (request.form.get("email") or "").strip()
        bin_iin = (request.form.get("bin_iin") or "").strip()
        client_comment = (request.form.get("client_comment") or "").strip()
        privacy_accepted = request.form.get("privacy_accepted")
        website = (request.form.get("website") or "").strip()

        if website:
            return redirect("/catalog")

        if not company_name or not contact_name or not phone or not privacy_accepted:
            flash("Заполните обязательные поля и подтвердите согласие")
            return render_template(
                "checkout.html",
                items=items,
                grand_total=grand_total,
                cart_count=len(items)
            )

        offer = CommercialOffer(
            client=company_name,
            contact_name=contact_name,
            phone=phone,
            email=email or None,
            bin_iin=bin_iin or None,
            client_comment=client_comment or None,
            status="new",
            source="website",
            manager_seen=False,
            access_token=uuid4().hex
        )
        db.session.add(offer)
        db.session.flush()

        for cart_item in items:
            product = cart_item["product"]
            db.session.add(CommercialOfferItem(
                offer_id=offer.id,
                product_id=product.id,
                quantity=cart_item["quantity"],
                product_name=product.name,
                unit=product.unit,
                price=product.price
            ))

        db.session.commit()
        session.pop("store_cart", None)

        return redirect(
            f"/quote/success/{offer.id}?token={offer.access_token}"
        )

    return render_template(
        "checkout.html",
        items=items,
        grand_total=grand_total,
        cart_count=len(items)
    )


@app.route("/quote/success/<int:offer_id>")
def public_quote_success(offer_id):
    token = request.args.get("token")
    offer = CommercialOffer.query.filter_by(
        id=offer_id,
        access_token=token
    ).first_or_404()

    grand_total = sum(
        float(item.quantity) * float(item.price or item.product.price)
        for item in offer.items
        if item.price is not None or item.product
    )
    return render_template(
        "quote_success.html",
        offer=offer,
        grand_total=grand_total,
        cart_count=0
    )


@app.route("/quote/download/<int:offer_id>/<token>")
def public_quote_download(offer_id, token):
    offer = CommercialOffer.query.filter_by(
        id=offer_id,
        access_token=token
    ).first_or_404()
    return create_offer_excel_response(offer)


# ---------------- AUTH ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form.get("user_login")
        password = request.form.get("user_password")

        user = User.query.filter_by(username=username).first()

        if user and user.password == password:
            language = current_language()
            session.clear()
            session["language"] = language
            session["user"] = user.username
            return redirect("/list")
        else:
            error = "Wrong login or password"

    return render_template("index.html", error_message=error)


# ---------------- ADD OPERATION ----------------
@app.route("/add", methods=["GET", "POST"])
def add():
    if "user" not in session:
        return redirect("/")
    user_name = {"maxat_cell": "Шайдоллин М.К.", "ereke_cell": "Токтаров Е.Н."}
    if request.method == "POST":
        amount = float(request.form.get("amount"))
        op_type = request.form.get("op_type")
        description = request.form.get("description")
        date = request.form.get("date") or str(datetime.now().date())
        user = user_name[session["user"]]

        op = Operation(
            amount=amount,
            op_type=op_type,
            description=description,
            date=date,
            user=user
        )

        db.session.add(op)
        db.session.commit()

        flash("Operation added")

    return render_template("add.html")


# ---------------- LIST ----------------
@app.route("/list")
def list_page():
    if "user" not in session:
        return redirect("/")

    operations = Operation.query.order_by(
        Operation.date.desc(),
        Operation.id.desc()
    ).all()
    return render_template("list.html", operations=operations)


# ---------------- DELETE ----------------
@app.route("/delete", methods=["POST"])
def delete():
    if "user" not in session:
        return redirect("/")
    
    op_id = request.form.get("id")

    op = Operation.query.get(op_id)
    if op:
        db.session.delete(op)
        db.session.commit()

    flash("Deleted")
    return redirect("/list")

#------------------ EDIT -----------------
@app.route("/edit", methods=["GET","POST"])
def edit_opr():
    if "user" not in session:
        return redirect("/")
    
    op_id = request.form.get("id")
    op = Operation.query.get(op_id)
    
    return render_template("/edit.html", op=op)

#-----------------UPDATE------------------
# ----------------- UPDATE ------------------
@app.route("/update", methods=["GET", "POST"])
def update_row():

    if "user" not in session:
        return redirect("/")
    user_name = {"maxat_cell": "Шайдоллин М.К.", "ereke_cell": "Токтаров Е.Н."}
    op = Operation.query.get_or_404(request.form.get("id_oper"))

    op.amount = float(request.form.get("amount"))
    op.op_type = request.form.get("op_type")
    op.description = request.form.get("description")
    op.date = request.form.get("date") or str(datetime.now().date())
    op.user = user_name[session["user"]]

    db.session.commit()

    flash("Operation changed")

    return redirect("/list")
# ---------------- REPORT ----------------
@app.route("/report", methods=["GET", "POST"])
def report():
    if "user" not in session:
        return redirect("/")

    operations = []
    income = 0
    expense = 0

    if request.method == "POST":
        d1 = request.form.get("date_bef")
        d2 = request.form.get("date_aft")

        operations = Operation.query.filter(
            Operation.date.between(d1, d2)
        ).all()

        

    all_ops = Operation.query.all()
   
    for op in all_ops:
        if op.op_type == "income":
            income += op.amount
        elif op.op_type == "expense":
            expense += op.amount

    return render_template(
        "report.html",
        operations=operations,
        cash_income=income,
        cash_expense=expense,
        cash_status=income - expense
    )


#--------------Commercial offer System-------------------

@app.route("/items", methods=["GET", "POST"])
def item_page():
    if "user" not in session:
        return redirect("/")

    selected_category_id = request.args.get("category_id", type=int)
    search = (request.args.get("q") or "").strip()
    editCategories = Category.query.order_by(Category.category_name).all()

    product_query = Product.query.options(joinedload(Product.category))

    if selected_category_id:
        product_query = product_query.filter(Product.category_id == selected_category_id)

    items = product_query.order_by(Product.category_id, Product.name).all()

    grouped_items = []
    categories_by_id = {category.id: category for category in editCategories}

    for item in items:
        category = categories_by_id.get(item.category_id)

        if not grouped_items or grouped_items[-1]["category_id"] != item.category_id:
            grouped_items.append({
                "category_id": item.category_id,
                "category_name": category_name(category) if category else translate("Без категории"),
                "items": []
            })

        grouped_items[-1]["items"].append(item)

    return render_template(
        "items.html",
        items=items,
        grouped_items=grouped_items,
        editCategories=editCategories,
        selected_category_id=selected_category_id,
        search=search
    )

@app.route("/add_item", methods=["GET", "POST"])
def add_item():
    category_id = None
    categories = Category.query.all()
    
    if "user" not in session:
        return redirect("/")
    if request.method == "POST":
        item_name = request.form.get("item_name")
        unit = request.form.get("unit")
        cost = float(request.form.get("cost"))
        category_id = request.form.get("category")
        
        itm = Product(
            name=item_name,
            name_kk=(request.form.get("item_name_kk") or "").strip() or None,
            unit=unit,
            price=cost,
            category_id=category_id
            
        )

        db.session.add(itm)
        db.session.commit()

        flash("Product added")

    return render_template("add_item.html", categories=categories, category_id=category_id)

#---------------- EDIT ITEM ----------------

#---------------- EDIT ITEM ----------------

@app.route("/edit_item", methods=["GET","POST"])
def edit_item():

    if "user" not in session:
        return redirect("/")

    item_id = request.form.get("item_id")

    item = Product.query.get(item_id)

    editCategories = Category.query.all()

    return render_template(
        "edit_item.html",
        item=item,
        editCategories=editCategories
    )


@app.route("/update_item", methods=["POST"])
def update_item():

    if "user" not in session:
        return redirect("/")

    item_id = request.form.get("item_id")
    item = Product.query.get(item_id)

    item.name = request.form.get("item_name")
    item.name_kk = (request.form.get("item_name_kk") or "").strip() or None
    item.unit = request.form.get("unit")
    item.price = float(request.form.get("cost"))
    item.category_id = request.form.get("category")

    db.session.commit()

    flash("Product updated")

    return redirect("/items")

#---------------- DELETE ITEM ----------------

@app.route("/delete_item", methods=["POST"])
def delete_item():
    if "user" not in session:
        return redirect("/")
    
    op_id = request.form.get("item_id")

    item = Product.query.get(op_id)
    if item:
        db.session.delete(item)
        db.session.commit()

    flash("Deleted")
    return redirect("/items")


@app.route("/stock", methods=["GET", "POST"])
def stock_page():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        product_id = request.form.get("product_id")
        quantity = float(request.form.get("quantity"))

        stock_item = Stock.query.filter_by(product_id=product_id).first()

        if stock_item:
            stock_item.quantity += quantity
        else:
            stock_item = Stock(
                product_id=product_id,
                quantity=quantity
            )
            db.session.add(stock_item)

        db.session.commit()
        flash("Товар добавлен на склад")

        return redirect("/stock")

    products = Product.query.all()
    stock_items = Stock.query.all()

    return render_template(
        "stock.html",
        products=products,
        stock_items=stock_items
    )

@app.route("/delete_stock/<int:stock_id>", methods=["POST"])
def delete_stock(stock_id):
    if "user" not in session:
        return redirect("/")

    stock_item = Stock.query.get_or_404(stock_id)

    db.session.delete(stock_item)
    db.session.commit()

    flash("Stock item deleted")

    return redirect("/stock")

@app.route("/add_category", methods=['GET', 'POST'])
def add_category():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        category = request.form.get("category")

        categ = Category(
            category_name=category,
            category_name_kk=(request.form.get("category_name_kk") or "").strip() or None,
        )

        db.session.add(categ)
        db.session.commit()

        flash("Category added")

        return redirect("/add_category")

    categories = Category.query.order_by(Category.category_name).all()

    return render_template("add_categories.html", categories=categories)

@app.route("/update_category/<int:category_id>", methods=["POST"])
def update_category(category_id):
    if "user" not in session:
        return redirect("/")

    category = Category.query.get_or_404(category_id)
    category_name = request.form.get("category_name")

    if category_name and category_name.strip():
        category.category_name = category_name.strip()
        category.category_name_kk = (request.form.get("category_name_kk") or "").strip() or None
        db.session.commit()
        flash("Category updated")

    return redirect("/add_category")

@app.route("/delete_category/<int:category_id>", methods=["POST"])
def delete_category(category_id):
    if "user" not in session:
        return redirect("/")

    category = Category.query.get_or_404(category_id)
    products_count = Product.query.filter_by(category_id=category.id).count()

    if products_count > 0:
        flash("Category has products and cannot be deleted")
        return redirect("/add_category")

    db.session.delete(category)
    db.session.commit()

    flash("Category deleted")

    return redirect("/add_category")

@app.route("/new_offer", methods=["GET", "POST"])
def new_offer():

    if "user" not in session:
        return redirect("/")

    offer_items = session.get("offer_items", [])

    if isinstance(offer_items, dict):
        offer_items = []

    product_ids = [item["product_id"] for item in offer_items]

    products = {}

    if product_ids:
        products = {
            product.id: product
            for product in Product.query.filter(Product.id.in_(product_ids)).all()
        }

    items_for_offer = []
    grand_total = 0

    for item in offer_items:
        product = products.get(item["product_id"])

        if not product:
            continue

        qty = float(item["qty"])
        total = product.price * qty
        grand_total += total

        items_for_offer.append({
            "row_id": item["row_id"],
            "product_id": product.id,
            "name": product_name(product),
            "unit": unit_name(product.unit),
            "price": product.price,
            "qty": qty,
            "total": total
        })

    return render_template(
        "new_offer.html",
        items_for_offer=items_for_offer,
        grand_total=grand_total
    )


@app.route("/chose_item", methods=["GET", "POST"])
def chose_item():
    if "user" not in session:
        return redirect("/")

    if request.args.get("search") == "1":
        return product_search()

    return render_template("chose_item.html")


@app.route("/product_search")
def product_search():
    if "user" not in session:
        return jsonify(error="Login required"), 401

    query = (request.args.get("q") or "").strip()[:200]
    page = max(request.args.get("page", 1, type=int), 1)
    page_size = 40
    products = Product.query.options(joinedload(Product.category))
    if query:
        products = products.filter(
            Product.name.icontains(query, autoescape=True)
            | Product.name_kk.icontains(query, autoescape=True)
        )
    rows = products.order_by(Product.name, Product.id).offset((page - 1) * page_size).limit(page_size + 1).all()
    return jsonify(
        items=[{
            "id": product.id,
            "name": product_name(product),
            "price": product.price,
            "unit": unit_name(product.unit),
            "category": category_name(product.category) if product.category else translate("Без категории")
        } for product in rows[:page_size]],
        has_next=len(rows) > page_size
    )


@app.route("/finish_offer", methods=["POST"])
def finish_offer():

    if "user" not in session:
        return redirect("/")

    offer_items = session.get("offer_items", [])

    if isinstance(offer_items, dict):
        offer_items = []

    for key, value in request.form.items():

        if not key.startswith("qty_"):
            continue

        if not value or value.strip() == "":
            continue

        try:
            qty = float(value)
        except ValueError:
            continue

        if qty <= 0:
            continue

        product_id = key.replace("qty_", "")

        offer_items.append({
            "row_id": uuid4().hex,
            "product_id": int(product_id),
            "qty": qty
        })

    session["offer_items"] = offer_items
    session.modified = True

    return redirect("/new_offer")

@app.route("/remove_offer_item/<row_id>", methods=["POST"])
def remove_offer_item(row_id):

    if "user" not in session:
        return redirect("/")

    offer_items = session.get("offer_items", [])

    offer_items = [
        item for item in offer_items
        if item["row_id"] != row_id
    ]

    session["offer_items"] = offer_items
    session.modified = True

    return redirect("/new_offer")


@app.route("/create_offer", methods=["POST"])
def create_offer():

    if "user" not in session:
        return redirect("/")

    client_name = request.form.get("client")
    status = request.form.get("status") or "new"

    # создаём КП
    offer = CommercialOffer(
        client=client_name,
        status=status
    )

    db.session.add(offer)
    db.session.commit()

    # теперь offer.id уже существует

    for key, value in request.form.items():

        if not key.startswith("qty_"):
            continue

        if not value.strip():
            continue

        qty = float(value)

        if qty <= 0:
            continue

        row_id = key.replace("qty_", "")
        product_id = request.form.get(f"product_id_{row_id}")

        if not product_id:
            continue

        product = db.session.get(Product, int(product_id))
        if not product:
            continue

        offer_item = CommercialOfferItem(
            offer_id=offer.id,
            product_id=product.id,
            quantity=qty,
            product_name=product.name,
            unit=product.unit,
            price=product.price
        )

        db.session.add(offer_item)

    db.session.commit()

    # очищаем session
    session.pop("offer_items", None)

    flash("Commercial offer created successfully!")

    return redirect("/new_offer")


@app.route("/offers")
def offers_page():
    if "user" not in session:
        return redirect("/")

    stat = {"paid": "Оплачено", "new": "Не оплачено"}

    offers = CommercialOffer.query.options(
        joinedload(CommercialOffer.items).joinedload(CommercialOfferItem.product)
    ).order_by(CommercialOffer.id.desc()).all()

    offers_data = {}

    for offer in offers:
        status_code = offer.status or "new"

        offers_data[offer.id] = {
            "id": offer.id,
            "client": offer.client,
            "created_at": offer.created_at.strftime("%d.%m.%Y") if offer.created_at else "",
            "status": translate(stat.get(status_code, "Не оплачено")),
            "status_code": status_code,
            "source": offer.source or "manager",
            "manager_seen": bool(offer.manager_seen),
            "contact_name": offer.contact_name or "",
            "phone": offer.phone or "",
            "email": offer.email or "",
            "bin_iin": offer.bin_iin or "",
            "client_comment": offer.client_comment or "",
            "items": []
        }

        for item in offer.items:
            product = item.product

            if not product and not item.product_name:
                continue

            price = float(item.price if item.price is not None else product.price)
            quantity = float(item.quantity)

            offers_data[offer.id]["items"].append({
                "name": product_name(product) if product and (not item.product_name or item.product_name == product.name) else item.product_name,
                "unit": unit_name(item.unit or product.unit),
                "price": price,
                "quantity": quantity,
                "total": price * quantity
            })

    return render_template(
        "offers.html",
        offers=offers,
        offers_data=offers_data,
        status_labels=stat,
        unseen_website_offers=sum(
            1 for offer in offers
            if offer.source == "website" and not offer.manager_seen
        )
    )

@app.route("/export_offer_excel/<int:offer_id>")
def export_offer_excel(offer_id):
    if "user" not in session:
        return redirect("/")

    offer = CommercialOffer.query.get_or_404(offer_id)
    return create_offer_excel_response(offer)


def create_offer_excel_response(offer):
    offer_items = CommercialOfferItem.query.filter_by(
        offer_id=offer.id
    ).all()

    product_ids = [item.product_id for item in offer_items]

    products = {}
    if product_ids:
        products = {
            product.id: product
            for product in Product.query.filter(Product.id.in_(product_ids)).all()
        }

    wb = Workbook()
    ws = wb.active
    ws.title = f"KP_{offer.id}"

    ws.merge_cells("A1:E1")
    company = translate("ТОО Cell Constructions")
    ws["A1"] = f"{company}. {translate('Коммерческое предложение №')}{offer.id}"
    ws["A1"].font = Font(size=16, bold=True)
    ws["A1"].alignment = Alignment(horizontal="center")

    ws["A3"] = translate("Клиент") + ":"
    ws["B3"] = offer.client

    ws["A4"] = translate("Статус") + ":"
    ws["B4"] = translate("Оплачено" if offer.status == "paid" else "Не оплачено")

    ws["A5"] = translate("Дата") + ":"
    ws["B5"] = offer.created_at.strftime("%d.%m.%Y") if offer.created_at else ""

    headers = [translate(key) for key in ("Товар", "Кол-во", "Ед.", "Цена", "Сумма")]
    ws.append([])
    ws.append(headers)

    header_row = 7
    for cell in ws[header_row]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="111827")
        cell.alignment = Alignment(horizontal="center")

    row_num = 8
    grand_total = 0

    for offer_item in offer_items:
        product = products.get(offer_item.product_id)

        if not product and not offer_item.product_name:
            continue

        quantity = float(offer_item.quantity)
        price = float(
            offer_item.price
            if offer_item.price is not None
            else product.price
        )
        display_name = offer_item.product_name or product.name
        if product and display_name == product.name:
            display_name = product_name(product)
        unit = unit_name(offer_item.unit or product.unit)
        total = quantity * price
        grand_total += total

        ws.append([
            display_name,
            quantity,
            unit,
            price,
            total
        ])

        row_num += 1

    ws.append(["", "", "", translate("Итого:"), grand_total])

    total_row = row_num
    ws[f"D{total_row}"].font = Font(bold=True)
    ws[f"E{total_row}"].font = Font(bold=True)

    ws.column_dimensions["A"].width = 35
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 12
    ws.column_dimensions["D"].width = 15
    ws.column_dimensions["E"].width = 15

    for row in ws.iter_rows(min_row=7, max_row=total_row):
        for cell in row:
            cell.alignment = Alignment(vertical="center")

    for row in ws.iter_rows(min_row=7, max_row=total_row, min_col=4, max_col=5):
        for cell in row:
            cell.number_format = '#,##0.00'

    file_stream = BytesIO()
    wb.save(file_stream)
    file_stream.seek(0)

    file_name = f"KP_{offer.id}_{offer.client}.xlsx"
    file_name = file_name.replace("/", "_").replace("\\", "_")

    return send_file(
        file_stream,
        as_attachment=True,
        download_name=file_name,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

def read_offer_edit_draft(offer, form):
    return {
        "client": form.get("client", ""),
        "status": "paid" if form.get("status") == "paid" else "new",
        "quantities": {str(item.id): form.get(f"qty_{item.id}", "") for item in offer.items},
        "removed": [str(item.id) for item in offer.items if form.get(f"remove_{item.id}")],
        "additions": {
            key.removeprefix("new_qty_"): value
            for key, value in form.items()
            if key.startswith("new_qty_") and not form.get(f"new_remove_{key.removeprefix('new_qty_')}")
        }
    }


@app.route("/edit_offer/<int:offer_id>/choose", methods=["POST"])
def choose_edit_offer_items(offer_id):
    if "user" not in session:
        return redirect("/")
    offer = CommercialOffer.query.get_or_404(offer_id)
    session[f"edit_offer_draft_{offer_id}"] = read_offer_edit_draft(offer, request.form)
    return redirect(url_for("edit_offer_item_picker", offer_id=offer_id))


@app.route("/edit_offer/<int:offer_id>/products", methods=["GET", "POST"])
def edit_offer_item_picker(offer_id):
    if "user" not in session:
        return redirect("/")
    offer = CommercialOffer.query.get_or_404(offer_id)
    draft_key = f"edit_offer_draft_{offer_id}"
    draft = session.get(draft_key)
    if not draft:
        return redirect(url_for("edit_offer", offer_id=offer_id))

    if request.method == "POST":
        additions = dict(draft["additions"])
        quantities = dict(draft["quantities"])
        removed = set(draft["removed"])
        existing = {item.product_id: item for item in offer.items}
        for key, raw in request.form.items():
            if not key.startswith("qty_") or not raw.strip():
                continue
            try:
                product_id = int(key.removeprefix("qty_"))
                quantity = float(raw)
            except (TypeError, ValueError):
                flash("Укажите корректное количество")
                return redirect(url_for("edit_offer_item_picker", offer_id=offer_id))
            if not db.session.get(Product, product_id) or not math.isfinite(quantity) or quantity <= 0:
                flash("Укажите корректное количество")
                return redirect(url_for("edit_offer_item_picker", offer_id=offer_id))
            if product_id in existing:
                item_id = str(existing[product_id].id)
                previous = 0 if item_id in removed else quantities.get(item_id, "0")
                try:
                    previous = float(previous)
                except (TypeError, ValueError):
                    previous = 0
                quantities[item_id] = str(previous + quantity)
                removed.discard(item_id)
            else:
                product_key = str(product_id)
                try:
                    previous = float(additions.get(product_key, 0))
                except (TypeError, ValueError):
                    previous = 0
                additions[product_key] = str(previous + quantity)
        draft.update(quantities=quantities, removed=list(removed), additions=additions)
        session[draft_key] = draft
        return redirect(url_for("edit_offer", offer_id=offer_id, draft=1))

    return render_template(
        "chose_item.html", edit_offer_id=offer_id
    )


@app.route("/edit_offer/<int:offer_id>", methods=["GET", "POST"])
def edit_offer(offer_id):
    if "user" not in session:
        return redirect("/")

    offer = CommercialOffer.query.options(
        joinedload(CommercialOffer.items).joinedload(CommercialOfferItem.product)
    ).filter_by(id=offer_id).first_or_404()

    if request.method == "POST":
        client = (request.form.get("client") or "").strip()
        status = request.form.get("status")

        def return_to_edit_draft(message):
            session[f"edit_offer_draft_{offer_id}"] = read_offer_edit_draft(offer, request.form)
            flash(message)
            return redirect(url_for("edit_offer", offer_id=offer_id, draft=1))

        if not client:
            return return_to_edit_draft("Укажите клиента")

        if status not in {"new", "paid"}:
            status = "new"

        updated_quantities = {}
        removed_item_ids = set()

        for item in offer.items:
            if request.form.get(f"remove_{item.id}"):
                removed_item_ids.add(item.id)
                continue

            try:
                quantity = float(request.form.get(f"qty_{item.id}", ""))
            except (TypeError, ValueError):
                return return_to_edit_draft("Укажите корректное количество")

            if not math.isfinite(quantity) or quantity <= 0:
                return return_to_edit_draft("Количество должно быть больше нуля")

            updated_quantities[item.id] = quantity

        additions = {}
        for key, raw in request.form.items():
            if not key.startswith("new_qty_") or request.form.get(f"new_remove_{key.removeprefix('new_qty_')}"):
                continue
            try:
                product_id = int(key.removeprefix("new_qty_"))
                quantity = float(raw)
            except (TypeError, ValueError):
                return return_to_edit_draft("Укажите корректное количество товара")
            product = db.session.get(Product, product_id)
            if not product or not math.isfinite(quantity) or quantity <= 0:
                return return_to_edit_draft("Товар или количество указаны неверно")
            additions[product_id] = (product, quantity)

        # Keep stock synchronized when this offer has already been deducted.
        if offer.stock_deducted:
            for item in list(offer.items):
                stock_item = Stock.query.filter_by(product_id=item.product_id).first()
                if not stock_item:
                    continue

                if item.id in removed_item_ids:
                    stock_item.quantity += item.quantity
                else:
                    stock_item.quantity -= updated_quantities[item.id] - item.quantity

        for item in list(offer.items):
            if item.id in removed_item_ids:
                db.session.delete(item)
            else:
                item.quantity = updated_quantities[item.id]

        for new_product_id, (product, new_quantity) in additions.items():
            existing_item = next(
                (
                    item for item in offer.items
                    if item.id not in removed_item_ids
                    and item.product_id == new_product_id
                ),
                None
            )

            if existing_item:
                existing_item.quantity += new_quantity
            else:
                db.session.add(CommercialOfferItem(
                    offer_id=offer.id,
                    product_id=new_product_id,
                    quantity=new_quantity,
                    product_name=product.name,
                    unit=product.unit,
                    price=product.price
                ))

            if offer.stock_deducted:
                stock_item = Stock.query.filter_by(product_id=new_product_id).first()
                if stock_item:
                    stock_item.quantity -= new_quantity

        offer.client = client
        offer.status = status
        db.session.flush()

        if status == "paid" and not offer.stock_deducted:
            deduct_stock_for_offer(offer)
            offer.stock_deducted = True

        db.session.commit()
        session.pop(f"edit_offer_draft_{offer_id}", None)
        flash("Commercial offer updated")
        return redirect("/offers")

    draft = session.get(f"edit_offer_draft_{offer_id}") if request.args.get("draft") == "1" else None
    added_products = []
    if draft and draft["additions"]:
        products = Product.query.filter(Product.id.in_([int(key) for key in draft["additions"]])).all()
        added_products = [(product, draft["additions"][str(product.id)]) for product in products]
    return render_template("edit_offer.html", offer=offer, draft=draft, added_products=added_products)


@app.route("/delete_offer/<int:offer_id>", methods=["POST"])
def delete_offer(offer_id):
    if "user" not in session:
        return redirect("/")

    offer = CommercialOffer.query.get_or_404(offer_id)

    CommercialOfferItem.query.filter_by(offer_id=offer.id).delete()

    db.session.delete(offer)
    db.session.commit()

    flash("Commercial offer deleted")

    return redirect("/offers")


@app.route("/accept_offer/<int:offer_id>", methods=["POST"])
def accept_offer(offer_id):
    if "user" not in session:
        return redirect("/")

    offer = CommercialOffer.query.get_or_404(offer_id)
    offer.manager_seen = True
    db.session.commit()
    flash("Commercial offer accepted")
    return redirect("/offers")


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


@app.route("/update_offer_status/<int:offer_id>", methods=["POST"])
def update_offer_status(offer_id):
    if "user" not in session:
        return redirect("/")

    offer = CommercialOffer.query.get_or_404(offer_id)

    if offer.status == "paid":
        offer.status = "new"
    else:
        offer.status = "paid"

        if not offer.stock_deducted:
            deduct_stock_for_offer(offer)
            offer.stock_deducted = True

    db.session.commit()

    flash("Offer status updated")

    return redirect("/offers")
# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    language = current_language()
    session.clear()
    session["language"] = language
    return redirect("/")


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)
