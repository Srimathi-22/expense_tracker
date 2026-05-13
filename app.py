from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import sqlite3
import bcrypt
import jwt
import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = "supersecretkey123"
JWT_SECRET = "jwtsecretkey123"

def get_db():
    conn = sqlite3.connect("expense.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            amount REAL NOT NULL,
            type TEXT NOT NULL,
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = session.get("token")
        if not token:
            return redirect(url_for("login"))
        try:
            data = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            current_user_id = data["user_id"]
        except:
            return redirect(url_for("login"))
        return f(current_user_id, *args, **kwargs)
    return decorated

@app.route("/")
def index():
    return redirect(url_for("login"))

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
        try:
            conn = get_db()
            conn.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                        (username, email, hashed))
            conn.commit()
            conn.close()
            return redirect(url_for("login"))
        except:
            return render_template("signup.html", error="User already exists!")
    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()
        if user and bcrypt.checkpw(password.encode("utf-8"), user["password"]):
            token = jwt.encode({
                "user_id": user["id"],
                "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24)
            }, JWT_SECRET, algorithm="HS256")
            session["token"] = token
            return redirect(url_for("dashboard"))
        return render_template("login.html", error="Invalid credentials!")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@token_required
def dashboard(current_user_id):
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (current_user_id,)).fetchone()
    expenses = conn.execute("SELECT * FROM expenses WHERE user_id = ? ORDER BY date DESC",
                           (current_user_id,)).fetchall()
    conn.close()
    total_income = sum(e["amount"] for e in expenses if e["type"] == "income")
    total_expense = sum(e["amount"] for e in expenses if e["type"] == "expense")
    balance = total_income - total_expense
    return render_template("dashboard.html", user=user, expenses=expenses,
                         total_income=total_income, total_expense=total_expense, balance=balance)

@app.route("/add_expense", methods=["POST"])
@token_required
def add_expense(current_user_id):
    data = request.json
    conn = get_db()
    conn.execute("INSERT INTO expenses (user_id, title, amount, type, category, date) VALUES (?, ?, ?, ?, ?, ?)",
                (current_user_id, data["title"], data["amount"], data["type"], data["category"], data["date"]))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route("/delete_expense/<int:id>", methods=["DELETE"])
@token_required
def delete_expense(current_user_id, id):
    conn = get_db()
    conn.execute("DELETE FROM expenses WHERE id = ? AND user_id = ?", (id, current_user_id))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

if __name__ == "__main__":
    init_db()
    app.run(debug=True)