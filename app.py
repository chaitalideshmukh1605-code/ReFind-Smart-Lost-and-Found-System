import webbrowser
import threading


import os
import sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "refind.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                item_type TEXT NOT NULL CHECK(item_type IN ('Lost', 'Found')),
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                location TEXT NOT NULL,
                item_date TEXT NOT NULL,
                contact TEXT NOT NULL,
                image_filename TEXT,
                status TEXT NOT NULL DEFAULT 'Open',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("home"))
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if not name or not email or not password:
            flash("Please fill in all required fields.", "danger")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
        elif password != confirm:
            flash("Passwords do not match.", "danger")
        else:
            try:
                with get_db() as db:
                    db.execute(
                        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                        (name, email, generate_password_hash(password))
                    )
                flash("Registration successful. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("An account with this email already exists.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            return redirect(url_for("home"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))

@app.route("/home")
@login_required
def home():
    with get_db() as db:
        total = db.execute("SELECT COUNT(*) FROM items WHERE status='Open'").fetchone()[0]
        lost = db.execute("SELECT COUNT(*) FROM items WHERE item_type='Lost' AND status='Open'").fetchone()[0]
        found = db.execute("SELECT COUNT(*) FROM items WHERE item_type='Found' AND status='Open'").fetchone()[0]
        recent = db.execute("""
            SELECT items.*, users.name AS reporter
            FROM items JOIN users ON users.id=items.user_id
            WHERE items.status='Open' ORDER BY items.id DESC LIMIT 6
        """).fetchall()
    return render_template("home.html", total=total, lost=lost, found=found, recent=recent)

def save_item(item_type):
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "").strip()
    description = request.form.get("description", "").strip()
    location = request.form.get("location", "").strip()
    item_date = request.form.get("item_date", "").strip()
    contact = request.form.get("contact", "").strip()
    if not all([title, category, description, location, item_date, contact]):
        flash("Please complete all required fields.", "danger")
        return False
    image = request.files.get("image")
    filename = None
    if image and image.filename:
        if not allowed_file(image.filename):
            flash("Image must be PNG, JPG, JPEG, GIF or WEBP.", "danger")
            return False
        filename = secure_filename(image.filename)
        stem, ext = os.path.splitext(filename)
        filename = f"{session['user_id']}_{stem}_{os.urandom(4).hex()}{ext.lower()}"
        image.save(os.path.join(UPLOAD_FOLDER, filename))
    with get_db() as db:
        db.execute("""
            INSERT INTO items
            (user_id, item_type, title, category, description, location, item_date, contact, image_filename)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (session["user_id"], item_type, title, category, description, location, item_date, contact, filename))
    flash(f"{item_type} item report submitted successfully.", "success")
    return True

@app.route("/report-lost", methods=["GET", "POST"])
@login_required
def report_lost():
    if request.method == "POST" and save_item("Lost"):
        return redirect(url_for("my_reports"))
    return render_template("report_item.html", item_type="Lost")

@app.route("/report-found", methods=["GET", "POST"])
@login_required
def report_found():
    if request.method == "POST" and save_item("Found"):
        return redirect(url_for("my_reports"))
    return render_template("report_item.html", item_type="Found")

@app.route("/browse")
@login_required
def browse_items():
    q = request.args.get("q", "").strip()
    item_type = request.args.get("type", "").strip()
    query = """SELECT items.*, users.name AS reporter FROM items
               JOIN users ON users.id=items.user_id WHERE items.status='Open'"""
    params = []
    if q:
        query += " AND (items.title LIKE ? OR items.category LIKE ? OR items.location LIKE ?)"
        params += [f"%{q}%"] * 3
    if item_type in ("Lost", "Found"):
        query += " AND items.item_type=?"
        params.append(item_type)
    query += " ORDER BY items.id DESC"
    with get_db() as db:
        items = db.execute(query, params).fetchall()
    return render_template("browse_items.html", items=items, q=q, item_type=item_type)

@app.route("/item/<int:item_id>")
@login_required
def item_detail(item_id):
    with get_db() as db:
        item = db.execute("""SELECT items.*, users.name AS reporter FROM items
                            JOIN users ON users.id=items.user_id WHERE items.id=?""", (item_id,)).fetchone()
    if not item:
        abort(404)
    return render_template("item_detail.html", item=item)

@app.route("/my-reports")
@login_required
def my_reports():
    with get_db() as db:
        items = db.execute("SELECT * FROM items WHERE user_id=? ORDER BY id DESC", (session["user_id"],)).fetchall()
    return render_template("my_reports.html", items=items)

@app.route("/item/<int:item_id>/status", methods=["POST"])
@login_required
def update_status(item_id):
    with get_db() as db:
        item = db.execute("SELECT * FROM items WHERE id=? AND user_id=?", (item_id, session["user_id"])).fetchone()
        if not item:
            abort(404)
        status = request.form.get("status")
        if status in ("Open", "Resolved"):
            db.execute("UPDATE items SET status=? WHERE id=?", (status, item_id))
            flash("Report status updated.", "success")
    return redirect(url_for("my_reports"))

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    with get_db() as db:
        user = db.execute("SELECT id, name, email, created_at FROM users WHERE id=?", (session["user_id"],)).fetchone()
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            if name:
                db.execute("UPDATE users SET name=? WHERE id=?", (name, session["user_id"]))
                session["name"] = name
                flash("Profile updated.", "success")
                return redirect(url_for("profile"))
            flash("Name cannot be empty.", "danger")
    return render_template("profile.html", user=user)

@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404



#if __name__ == "__main__":
  #  os.makedirs(UPLOAD_FOLDER, exist_ok=True)
 #   init_db()
 #   app.run(debug=True)


 
 
if __name__ == "__main__":
    init_db()

    def open_browser():
        webbrowser.open_new(
            "http://127.0.0.1:5000/register"
        )

    threading.Timer(1.5, open_browser).start()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )

