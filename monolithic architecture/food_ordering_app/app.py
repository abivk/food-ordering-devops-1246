import os
import secrets
import sqlite3
from contextlib import closing
from functools import wraps
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "FLASK_SECRET_KEY", "local-development-key-change-before-deployment"
)
DATABASE = Path(os.environ.get("DATABASE_PATH", Path(__file__).with_name("food_ordering.db")))
ORDER_STATUSES = ("Received", "Preparing", "Picked up", "Delivered")
PAYMENT_METHODS = {"cash": "Cash on delivery", "card_demo": "Demo card payment"}


def connect_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def ensure_column(db, table, column, declaration):
    columns = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
    if column not in columns:
        db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")


def initialize_db():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect_db()) as db, db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('customer', 'delivery')),
                phone TEXT NOT NULL DEFAULT '',
                address TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS restaurants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                cuisine TEXT NOT NULL,
                description TEXT NOT NULL,
                delivery_fee REAL NOT NULL DEFAULT 0 CHECK (delivery_fee >= 0)
            );

            CREATE TABLE IF NOT EXISTS menu_items (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL,
                price REAL NOT NULL CHECK (price >= 0)
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                delivery_address TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS order_items (
                order_id INTEGER NOT NULL REFERENCES orders(id),
                menu_item_id INTEGER NOT NULL REFERENCES menu_items(id),
                quantity INTEGER NOT NULL CHECK (quantity > 0),
                unit_price REAL NOT NULL CHECK (unit_price >= 0)
            );

            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL UNIQUE REFERENCES orders(id),
                method TEXT NOT NULL,
                status TEXT NOT NULL,
                amount REAL NOT NULL CHECK (amount >= 0),
                reference TEXT NOT NULL
            );
            """
        )
        ensure_column(db, "menu_items", "restaurant_id", "INTEGER REFERENCES restaurants(id)")
        ensure_column(db, "orders", "user_id", "INTEGER REFERENCES users(id)")
        ensure_column(db, "orders", "restaurant_id", "INTEGER REFERENCES restaurants(id)")
        ensure_column(db, "orders", "status", "TEXT NOT NULL DEFAULT 'Received'")
        ensure_column(db, "orders", "payment_method", "TEXT NOT NULL DEFAULT 'cash'")
        ensure_column(db, "orders", "payment_status", "TEXT NOT NULL DEFAULT 'Pending'")
        ensure_column(db, "orders", "delivery_partner_id", "INTEGER REFERENCES users(id)")

        db.executemany(
            """
            INSERT OR IGNORE INTO restaurants (name, cuisine, description, delivery_fee)
            VALUES (?, ?, ?, ?)
            """,
            [
                ("Green Garden Kitchen", "Healthy", "Fresh salads, bowls, and wholesome meals.", 2.00),
                ("City Burger House", "Burgers", "Grilled classics made fresh to order.", 1.50),
                ("Bella Napoli Pizza", "Italian", "Hand-stretched pizzas with simple ingredients.", 2.50),
            ],
        )
        restaurant_ids = {
            row["name"]: row["id"]
            for row in db.execute("SELECT id, name FROM restaurants")
        }
        db.execute(
            "UPDATE menu_items SET restaurant_id = ? WHERE name IN (?, ?)",
            (restaurant_ids["City Burger House"], "Classic Burger", "Crispy Fries"),
        )
        db.execute(
            "UPDATE menu_items SET restaurant_id = ? WHERE name = ?",
            (restaurant_ids["Bella Napoli Pizza"], "Margherita Pizza"),
        )
        db.execute(
            "UPDATE menu_items SET restaurant_id = ? WHERE name = ?",
            (restaurant_ids["Green Garden Kitchen"], "Garden Salad"),
        )
        db.executemany(
            """
            INSERT OR IGNORE INTO menu_items (name, description, price, restaurant_id)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    "Classic Burger",
                    "Grilled patty, lettuce, tomato, and house sauce.",
                    9.50,
                    restaurant_ids["City Burger House"],
                ),
                (
                    "Margherita Pizza",
                    "Tomato, mozzarella, and fresh basil.",
                    12.00,
                    restaurant_ids["Bella Napoli Pizza"],
                ),
                (
                    "Garden Salad",
                    "Mixed greens, seasonal vegetables, and vinaigrette.",
                    7.25,
                    restaurant_ids["Green Garden Kitchen"],
                ),
                (
                    "Crispy Fries",
                    "Golden fries with a pinch of sea salt.",
                    3.50,
                    restaurant_ids["City Burger House"],
                ),
                (
                    "Roasted Veggie Bowl",
                    "Seasonal roasted vegetables over herbed grains.",
                    10.25,
                    restaurant_ids["Green Garden Kitchen"],
                ),
                (
                    "Four Cheese Pizza",
                    "Mozzarella, parmesan, fontina, and gorgonzola.",
                    14.50,
                    restaurant_ids["Bella Napoli Pizza"],
                ),
            ],
        )
        db.execute(
            """
            UPDATE orders
            SET payment_status = CASE
                WHEN payment_status = 'pending' THEN 'Pending'
                ELSE payment_status
            END
            """
        )


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please sign in to continue.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def role_required(role):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if g.user["role"] != role:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


@app.before_request
def load_user():
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
        return
    with closing(connect_db()) as db:
        g.user = db.execute(
            "SELECT id, name, email, role, phone, address FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    if g.user is None:
        session.clear()


def get_cart_items(db):
    cart = session.get("cart", {})
    if not cart:
        return []
    item_ids = [int(item_id) for item_id in cart]
    placeholders = ",".join("?" for _ in item_ids)
    items = db.execute(
        f"""
        SELECT mi.id, mi.name, mi.description, mi.price, mi.restaurant_id,
               r.name AS restaurant_name
        FROM menu_items AS mi
        JOIN restaurants AS r ON r.id = mi.restaurant_id
        WHERE mi.id IN ({placeholders})
        """,
        item_ids,
    ).fetchall()
    return [
        {**dict(item), "quantity": int(cart[str(item["id"])])}
        for item in items
    ]


@app.get("/")
def index():
    search = request.args.get("q", "").strip()
    with closing(connect_db()) as db:
        restaurants = db.execute(
            """
            SELECT r.id, r.name, r.cuisine, r.description, r.delivery_fee,
                   COUNT(mi.id) AS menu_count
            FROM restaurants AS r
            LEFT JOIN menu_items AS mi ON mi.restaurant_id = r.id
            WHERE r.name LIKE ? OR r.cuisine LIKE ? OR r.description LIKE ?
            GROUP BY r.id
            ORDER BY r.name
            """,
            (f"%{search}%", f"%{search}%", f"%{search}%"),
        ).fetchall()
    return render_template("index.html", restaurants=restaurants, search=search)


@app.get("/restaurants/<int:restaurant_id>")
def restaurant_detail(restaurant_id):
    with closing(connect_db()) as db:
        restaurant = db.execute(
            "SELECT * FROM restaurants WHERE id = ?", (restaurant_id,)
        ).fetchone()
        if restaurant is None:
            abort(404)
        menu_items = db.execute(
            """
            SELECT id, name, description, price
            FROM menu_items WHERE restaurant_id = ? ORDER BY name
            """,
            (restaurant_id,),
        ).fetchall()
    return render_template(
        "restaurant.html", restaurant=restaurant, menu_items=menu_items
    )


@app.get("/register")
def register():
    if g.user is not None:
        return redirect(url_for("index"))
    return render_template("register.html")


@app.post("/register")
def create_account():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    role = request.form.get("role", "customer")
    if not name or "@" not in email or len(password) < 8:
        flash("Enter your name, a valid email, and a password of at least 8 characters.", "error")
        return render_template("register.html"), 400
    if role not in ("customer", "delivery"):
        abort(400)

    with closing(connect_db()) as db, db:
        try:
            cursor = db.execute(
                """
                INSERT INTO users (name, email, password_hash, role)
                VALUES (?, ?, ?, ?)
                """,
                (name, email, generate_password_hash(password), role),
            )
        except sqlite3.IntegrityError:
            flash("An account with that email already exists.", "error")
            return render_template("register.html"), 409
        session.clear()
        session["user_id"] = cursor.lastrowid
    flash("Your account is ready.", "success")
    return redirect(url_for("index"))


@app.get("/login")
def login():
    if g.user is not None:
        return redirect(url_for("index"))
    return render_template("login.html")


@app.post("/login")
def sign_in():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    with closing(connect_db()) as db:
        user = db.execute(
            "SELECT id, password_hash FROM users WHERE email = ?", (email,)
        ).fetchone()
    if user is None or not check_password_hash(user["password_hash"], password):
        flash("Email or password is incorrect.", "error")
        return render_template("login.html"), 401
    next_page = request.args.get("next", "")
    if not next_page.startswith("/") or next_page.startswith("//"):
        next_page = url_for("index")
    session.clear()
    session["user_id"] = user["id"]
    return redirect(next_page)


@app.post("/logout")
@login_required
def logout():
    session.clear()
    flash("You have signed out.", "success")
    return redirect(url_for("index"))


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        if not name:
            flash("Name cannot be empty.", "error")
            return render_template("profile.html"), 400
        with closing(connect_db()) as db, db:
            db.execute(
                "UPDATE users SET name = ?, phone = ?, address = ? WHERE id = ?",
                (name, phone, address, g.user["id"]),
            )
        flash("Profile updated.", "success")
        return redirect(url_for("profile"))
    return render_template("profile.html")


@app.post("/cart/add")
@role_required("customer")
def add_to_cart():
    try:
        item_id = int(request.form.get("menu_item_id", ""))
        quantity = int(request.form.get("quantity", "1"))
    except ValueError:
        abort(400)
    if not 1 <= quantity <= 20:
        abort(400)

    with closing(connect_db()) as db:
        item = db.execute(
            "SELECT id, restaurant_id FROM menu_items WHERE id = ?", (item_id,)
        ).fetchone()
    if item is None:
        abort(404)

    cart = session.get("cart", {})
    if cart:
        existing_restaurant = next(iter(cart))
        with closing(connect_db()) as db:
            existing_item = db.execute(
                "SELECT restaurant_id FROM menu_items WHERE id = ?",
                (int(existing_restaurant),),
            ).fetchone()
        if existing_item is not None and existing_item["restaurant_id"] != item["restaurant_id"]:
            flash("Your cart can contain items from one restaurant at a time.", "error")
            return redirect(url_for("restaurant_detail", restaurant_id=item["restaurant_id"]))
    cart[str(item_id)] = min(int(cart.get(str(item_id), 0)) + quantity, 20)
    session["cart"] = cart
    flash("Added to your cart.", "success")
    return redirect(url_for("cart"))


@app.get("/cart")
@role_required("customer")
def cart():
    with closing(connect_db()) as db:
        items = get_cart_items(db)
    return render_template("cart.html", items=items)


@app.post("/cart/update")
@role_required("customer")
def update_cart():
    cart_items = session.get("cart", {})
    for item_id in list(cart_items):
        try:
            quantity = int(request.form.get(f"quantity_{item_id}", "0"))
        except ValueError:
            abort(400)
        if quantity < 0 or quantity > 20:
            abort(400)
        if quantity == 0:
            cart_items.pop(item_id)
        else:
            cart_items[item_id] = quantity
    session["cart"] = cart_items
    flash("Cart updated.", "success")
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["GET", "POST"])
@role_required("customer")
def checkout():
    with closing(connect_db()) as db:
        items = get_cart_items(db)
        if not items:
            flash("Add an item before checking out.", "error")
            return redirect(url_for("index"))
        restaurant_id = items[0]["restaurant_id"]
        restaurant = db.execute(
            "SELECT id, delivery_fee FROM restaurants WHERE id = ?", (restaurant_id,)
        ).fetchone()
    total = sum(item["price"] * item["quantity"] for item in items) + restaurant["delivery_fee"]

    if request.method == "POST":
        address = request.form.get("delivery_address", "").strip()
        method = request.form.get("payment_method", "")
        if not address or method not in PAYMENT_METHODS:
            flash("Enter a delivery address and select a payment method.", "error")
            return render_template(
                "checkout.html", items=items, restaurant=restaurant, total=total
            ), 400
        payment_status = "Demo successful" if method == "card_demo" else "Pending"
        with closing(connect_db()) as db, db:
            cursor = db.execute(
                """
                INSERT INTO orders
                    (user_id, restaurant_id, delivery_address, status,
                     payment_method, payment_status)
                VALUES (?, ?, ?, 'Received', ?, ?)
                """,
                (g.user["id"], restaurant_id, address, method, payment_status),
            )
            order_id = cursor.lastrowid
            db.executemany(
                """
                INSERT INTO order_items (order_id, menu_item_id, quantity, unit_price)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (order_id, item["id"], item["quantity"], item["price"])
                    for item in items
                ],
            )
            db.execute(
                """
                INSERT INTO payments (order_id, method, status, amount, reference)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    order_id,
                    method,
                    payment_status,
                    total,
                    f"DEMO-{secrets.token_hex(6).upper()}",
                ),
            )
        session.pop("cart", None)
        flash("Order placed.", "success")
        return redirect(url_for("order_detail", order_id=order_id))

    address = g.user["address"]
    return render_template(
        "checkout.html",
        items=items,
        restaurant=restaurant,
        total=total,
        address=address,
    )


def get_order(db, order_id):
    order = db.execute(
        """
        SELECT o.*, r.name AS restaurant_name, r.delivery_fee,
               u.name AS delivery_partner_name,
               p.status AS payment_record_status, p.reference AS payment_reference
        FROM orders AS o
        JOIN restaurants AS r ON r.id = o.restaurant_id
        LEFT JOIN users AS u ON u.id = o.delivery_partner_id
        LEFT JOIN payments AS p ON p.order_id = o.id
        WHERE o.id = ?
        """,
        (order_id,),
    ).fetchone()
    if order is None:
        abort(404)
    return order


@app.get("/orders")
@role_required("customer")
def order_history():
    with closing(connect_db()) as db:
        orders = db.execute(
            """
            SELECT o.id, o.created_at, o.status, o.payment_status,
                   r.name AS restaurant_name
            FROM orders AS o
            JOIN restaurants AS r ON r.id = o.restaurant_id
            WHERE o.user_id = ?
            ORDER BY o.id DESC
            """,
            (g.user["id"],),
        ).fetchall()
    return render_template("orders.html", orders=orders)


@app.get("/orders/<int:order_id>")
@role_required("customer")
def order_detail(order_id):
    with closing(connect_db()) as db:
        order = get_order(db, order_id)
        if order["user_id"] != g.user["id"]:
            abort(404)
        items = db.execute(
            """
            SELECT m.name, oi.quantity, oi.unit_price
            FROM order_items AS oi
            JOIN menu_items AS m ON m.id = oi.menu_item_id
            WHERE oi.order_id = ?
            """,
            (order_id,),
        ).fetchall()
        subtotal = sum(item["quantity"] * item["unit_price"] for item in items)
        total = subtotal + order["delivery_fee"]
    return render_template(
        "order_detail.html",
        order=order,
        items=items,
        subtotal=subtotal,
        total=total,
        statuses=ORDER_STATUSES,
    )


@app.get("/delivery")
@role_required("delivery")
def delivery_dashboard():
    with closing(connect_db()) as db:
        orders = db.execute(
            """
            SELECT o.id, o.created_at, o.delivery_address, o.status,
                   r.name AS restaurant_name, u.name AS customer_name,
                   o.delivery_partner_id
            FROM orders AS o
            JOIN restaurants AS r ON r.id = o.restaurant_id
            JOIN users AS u ON u.id = o.user_id
            WHERE o.delivery_partner_id IS NULL OR o.delivery_partner_id = ?
            ORDER BY o.id DESC
            """,
            (g.user["id"],),
        ).fetchall()
    return render_template("delivery.html", orders=orders, statuses=ORDER_STATUSES)


@app.post("/delivery/<int:order_id>/claim")
@role_required("delivery")
def claim_delivery(order_id):
    with closing(connect_db()) as db, db:
        cursor = db.execute(
            """
            UPDATE orders SET delivery_partner_id = ?
            WHERE id = ? AND delivery_partner_id IS NULL AND status != 'Delivered'
            """,
            (g.user["id"], order_id),
        )
        if cursor.rowcount == 0:
            flash("That delivery is no longer available.", "error")
        else:
            flash(f"Delivery #{order_id} assigned to you.", "success")
    return redirect(url_for("delivery_dashboard"))


@app.post("/delivery/<int:order_id>/status")
@role_required("delivery")
def update_delivery_status(order_id):
    status = request.form.get("status", "")
    if status not in ORDER_STATUSES:
        abort(400)
    with closing(connect_db()) as db, db:
        order = db.execute(
            "SELECT status FROM orders WHERE id = ? AND delivery_partner_id = ?",
            (order_id, g.user["id"]),
        ).fetchone()
        if order is None:
            abort(404)
        current_index = ORDER_STATUSES.index(order["status"])
        if current_index == len(ORDER_STATUSES) - 1 or status != ORDER_STATUSES[current_index + 1]:
            flash("Update the delivery one stage at a time.", "error")
            return redirect(url_for("delivery_dashboard"))
        cursor = db.execute(
            """
            UPDATE orders SET status = ?
            WHERE id = ? AND delivery_partner_id = ? AND status = ?
            """,
            (status, order_id, g.user["id"], order["status"]),
        )
        if cursor.rowcount == 0:
            flash("The order changed; refresh and try again.", "error")
            return redirect(url_for("delivery_dashboard"))
    flash(f"Order #{order_id} status updated.", "success")
    return redirect(url_for("delivery_dashboard"))


initialize_db()


if __name__ == "__main__":
    app.run(debug=True)
