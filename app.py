from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3, os
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
DB = os.path.join(os.path.dirname(__file__), "matchday.db")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team_name TEXT NOT NULL, captain TEXT NOT NULL, sport TEXT NOT NULL,
            contact TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sport TEXT NOT NULL, team_a TEXT NOT NULL, team_b TEXT NOT NULL,
            match_date TEXT, match_time TEXT, venue TEXT,
            score_a TEXT DEFAULT '', score_b TEXT DEFAULT '',
            winner TEXT DEFAULT 'To be announced')""")

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    with connect() as con:
        teams = con.execute("SELECT * FROM teams ORDER BY id DESC").fetchall()
        matches = con.execute("SELECT * FROM matches ORDER BY match_date, match_time").fetchall()
    return render_template("index.html", teams=teams, matches=matches)

@app.route("/register", methods=["POST"])
def register():
    team = request.form.get("team_name", "").strip()
    captain = request.form.get("captain", "").strip()
    sport = request.form.get("sport", "").strip()
    contact = request.form.get("contact", "").strip()
    if not team or not captain or sport not in ["Volleyball", "Cricket", "Football", "Kabaddi"]:
        flash("Please complete all required fields.")
    else:
        with connect() as con:
            con.execute("INSERT INTO teams (team_name, captain, sport, contact) VALUES (?, ?, ?, ?)",
                        (team, captain, sport, contact))
        flash("Team registered successfully!")
    return redirect(url_for("home") + "#register")

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin"))
        flash("Incorrect password. Please try again.")
    return render_template("login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/admin")
@admin_required
def admin():
    with connect() as con:
        teams = con.execute("SELECT * FROM teams ORDER BY id DESC").fetchall()
        matches = con.execute("SELECT * FROM matches ORDER BY id DESC").fetchall()
    return render_template("admin.html", teams=teams, matches=matches)

@app.route("/admin/add-match", methods=["POST"])
@admin_required
def add_match():
    sport = request.form.get("sport", "")
    team_a = request.form.get("team_a", "").strip()
    team_b = request.form.get("team_b", "").strip()
    if sport and team_a and team_b and team_a != team_b:
        with connect() as con:
            con.execute("""INSERT INTO matches (sport, team_a, team_b, match_date, match_time, venue)
                VALUES (?, ?, ?, ?, ?, ?)""",
                (sport, team_a, team_b, request.form.get("match_date", ""),
                 request.form.get("match_time", ""), request.form.get("venue", "")))
        flash("Match added.")
    else:
        flash("Enter two different teams and choose a sport.")
    return redirect(url_for("admin"))

@app.route("/admin/update/<int:match_id>", methods=["POST"])
@admin_required
def update_match(match_id):
    a = request.form.get("score_a", "").strip()
    b = request.form.get("score_b", "").strip()
    winner = request.form.get("winner", "To be announced").strip()
    with connect() as con:
        con.execute("UPDATE matches SET score_a=?, score_b=?, winner=? WHERE id=?",
                    (a, b, winner, match_id))
    flash("Match result updated.")
    return redirect(url_for("admin"))

@app.route("/admin/delete/<int:match_id>", methods=["POST"])
@admin_required
def delete_match(match_id):
    with connect() as con:
        con.execute("DELETE FROM matches WHERE id=?", (match_id,))
    flash("Match deleted.")
    return redirect(url_for("admin"))

init_db()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
