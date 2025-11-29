import os
from cs50 import SQL
from flask import Flask, redirect, render_template, request, session, jsonify
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import date, timedelta

from helpers import apology, login_required

app = Flask(__name__)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
# for dev use a default; in production set env SECRET_KEY
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")
Session(app)

# DB (sqlite file)
db = SQL("sqlite:///habit.db")

# Create tables if not exist
db.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    hash TEXT NOT NULL
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS habits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    frequency TEXT NOT NULL DEFAULT 'daily',
    start_date DATE DEFAULT (DATE('now')),
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id)
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS completions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    habit_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    date DATE NOT NULL,
    done INTEGER NOT NULL,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(habit_id) REFERENCES habits(id),
    FOREIGN KEY(user_id) REFERENCES users(id),
    UNIQUE(habit_id, date)
)
""")

def today_str():
    return date.today().isoformat()

def compute_streak(user_id, habit_id):
    """Compute consecutive days (including today) with done==1."""
    streak = 0
    cur = date.today()
    while True:
        row = db.execute(
            "SELECT done FROM completions WHERE user_id = ? AND habit_id = ? AND date = ?",
            user_id, habit_id, cur.isoformat()
        )
        if row and row[0].get("done") == 1:
            streak += 1
            cur = cur - timedelta(days=1)
        else:
            break
    return streak

@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response

# ---------------- AUTH ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        if not username:
            return apology("must provide username", 400)
        if not password:
            return apology("must provide password", 400)
        if password != confirmation:
            return apology("passwords do not match", 400)

        try:
            db.execute("INSERT INTO users (username, hash) VALUES (?, ?)",
                       username, generate_password_hash(password))
        except Exception:
            return apology("username already exists", 400)

        user = db.execute("SELECT id FROM users WHERE username = ?", username)
        session["user_id"] = user[0]["id"]
        return redirect("/")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()
    if request.method == "POST":
        if not request.form.get("username"):
            return apology("must provide username", 403)
        if not request.form.get("password"):
            return apology("must provide password", 403)

        rows = db.execute("SELECT * FROM users WHERE username = ?", request.form.get("username"))
        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], request.form.get("password")):
            return apology("invalid username and/or password", 403)

        session["user_id"] = rows[0]["id"]
        return redirect("/")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ---------------- DASHBOARD ----------------
@app.route("/")
@login_required
def index():
    uid = session["user_id"]
    habits = db.execute("SELECT * FROM habits WHERE user_id = ? ORDER BY created DESC", uid)
    today = today_str()
    for h in habits:
        comp = db.execute("SELECT done FROM completions WHERE user_id = ? AND habit_id = ? AND date = ?", uid, h["id"], today)
        h["done_today"] = bool(comp and comp[0].get("done") == 1)
        h["streak"] = compute_streak(uid, h["id"])
    return render_template("index.html", habits=habits)

# ---------------- HABIT CRUD ----------------
@app.route("/habit/create", methods=["GET", "POST"])
@login_required
def habit_create():
    if request.method == "POST":
        title = request.form.get("title")
        description = request.form.get("description")
        frequency = request.form.get("frequency") or "daily"
        if not title:
            return apology("must provide title", 400)
        try:
            db.execute("INSERT INTO habits (user_id, title, description, frequency) VALUES (?, ?, ?, ?)",
                       session["user_id"], title, description, frequency)
        except Exception:
            return apology("could not create habit", 500)
        return redirect("/")
    return render_template("habit_create.html")

@app.route("/habit/<int:hid>/edit", methods=["GET", "POST"])
@login_required
def habit_edit(hid):
    uid = session["user_id"]
    row = db.execute("SELECT * FROM habits WHERE id = ? AND user_id = ?", hid, uid)
    if not row:
        return apology("not found", 404)
    habit = row[0]
    if request.method == "POST":
        title = request.form.get("title")
        description = request.form.get("description")
        frequency = request.form.get("frequency") or "daily"
        if not title:
            return apology("must provide title", 400)
        db.execute("UPDATE habits SET title = ?, description = ?, frequency = ? WHERE id = ? AND user_id = ?",
                   title, description, frequency, hid, uid)
        return redirect("/")
    return render_template("habit_edit.html", habit=habit)

@app.route("/habit/<int:hid>/delete", methods=["POST"])
@login_required
def habit_delete(hid):
    uid = session["user_id"]
    db.execute("DELETE FROM completions WHERE habit_id = ? AND user_id = ?", hid, uid)
    db.execute("DELETE FROM habits WHERE id = ? AND user_id = ?", hid, uid)
    return redirect("/")

# ---------------- MARK (AJAX) ----------------
@app.route("/mark", methods=["POST"])
@login_required
def mark():
    uid = session["user_id"]
    habit_id = request.form.get("habit_id")
    action = request.form.get("action") or "done"

    if not habit_id:
        return jsonify({"success": False, "error": "missing habit_id"}), 400

    done_val = 1 if action == "done" else 0
    today = today_str()

    try:
        # try insert
        db.execute("INSERT INTO completions (habit_id, user_id, date, done) VALUES (?, ?, ?, ?)",
                   habit_id, uid, today, done_val)
    except Exception:
        # if unique constraint, update
        db.execute("UPDATE completions SET done = ? WHERE habit_id = ? AND user_id = ? AND date = ?",
                   done_val, habit_id, uid, today)

    # compute streak to return
    try:
        new_streak = compute_streak(uid, int(habit_id))
    except Exception:
        new_streak = None

    return jsonify({"success": True, "habit_id": int(habit_id), "done": done_val, "streak": new_streak})

# ---------------- API stats for chart ----------------
@app.route("/api/stats")
@login_required
def api_stats():
    uid = session["user_id"]
    # returns last 30 days counts
    today = date.today()
    dates = []
    counts = []
    for i in range(29, -1, -1):
        d = today - timedelta(days=i)
        dstr = d.isoformat()
        dates.append(dstr)
        row = db.execute("SELECT SUM(done) AS s FROM completions WHERE user_id = ? AND date = ?", uid, dstr)
        s = row[0]['s'] if row and row[0].get('s') is not None else 0
        counts.append(int(s))
    return jsonify({"dates": dates, "counts": counts})

# ---------------- History ----------------
@app.route("/history")
@login_required
def history():
    uid = session["user_id"]
    rows = db.execute("""
        SELECT c.date, c.done, h.title
        FROM completions c
        JOIN habits h ON c.habit_id = h.id
        WHERE c.user_id = ?
        ORDER BY c.date DESC, c.created DESC
        LIMIT 500
    """, uid)
    return render_template("history.html", rows=rows)

if __name__ == "__main__":
    app.run(debug=True)
