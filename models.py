from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

# ---------------- USER ----------------
class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


# ---------------- OPERATIONS ----------------
class Operation(db.Model):
    __tablename__ = "operations"

    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float, nullable=False)
    op_type = db.Column(db.String(50), nullable=False)  # income / expense
    description = db.Column(db.String(255))
    date = db.Column(db.String(50))
    user = db.Column(db.String(100), nullable=False)



#------------COMMERCIAL OFFER SYSTEM-------

# ---------------- CATEGORY ----------------
class Category(db.Model):
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)

    category_name = db.Column(db.String(200), nullable=False)
    category_name_kk = db.Column(db.String(200))
    
    
    products = db.relationship(
        "Product",
        backref="category",
        lazy=True
    )

# ---------------- PRODUCTS ----------------

class Product(db.Model):
    __tablename__ = "product"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(200), nullable=False)
    name_kk = db.Column(db.String(200))

    price = db.Column(db.Float, nullable=False)

    unit = db.Column(db.String(20), nullable=False)

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id"),
        nullable=False
    )


#-------------------STOCK-------------------
class Stock(db.Model):
    __tablename__ = "stock"
    
    id = db.Column(db.Integer, primary_key=True)
    
    quantity = db.Column(db.Float, nullable=False)

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False
    )

    product = db.relationship(
        "Product",
        backref="stock_items"
    )

# ---------------- COMMERCIAL OFFERS ----------------

class CommercialOffer(db.Model):
    __tablename__ = "commercial_offer"

    id = db.Column(db.Integer, primary_key=True)

    client = db.Column(db.String(200), nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    status = db.Column(db.String(50), default="new")   
    
    stock_deducted = db.Column(db.Boolean, default=False)

    source = db.Column(db.String(30), default="manager", nullable=False)

    contact_name = db.Column(db.String(200))

    phone = db.Column(db.String(50))

    email = db.Column(db.String(200))

    bin_iin = db.Column(db.String(20))

    client_comment = db.Column(db.Text)

    manager_seen = db.Column(db.Boolean, default=True, nullable=False)

    access_token = db.Column(db.String(64), unique=True)



# ---------------- OFFER ITEMS ----------------

class CommercialOfferItem(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    quantity = db.Column(db.Float, nullable=False)

    product_name = db.Column(db.String(200))

    unit = db.Column(db.String(20))

    price = db.Column(db.Float)

    # ---------- FOREIGN KEYS ----------

    offer_id = db.Column(
        db.Integer,
        db.ForeignKey("commercial_offer.id"),
        nullable=False
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False
    )

    # ---------- RELATIONSHIPS ----------

    product = db.relationship(
        "Product",
        backref="offer_items"
    )

    offer = db.relationship(
        "CommercialOffer",
        backref="items"
    )

  
