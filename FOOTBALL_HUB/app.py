from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "football-hub-demo-key"
DB = Path(__file__).with_name("football.db")

SAMPLE_TEAMS = [
    (1, "Real Madrid", "Spain", "⚪"),
    (2, "Barcelona", "Spain", "🔵🔴"),
    (3, "Atletico Madrid", "Spain", "🔴⚪"),
    (4, "Manchester City", "England", "🔵"),
    (5, "Liverpool", "England", "🔴"),
    (6, "Arsenal", "England", "🔴⚪"),
    (7, "Bayern Munich", "Germany", "🔴"),
    (8, "Borussia Dortmund", "Germany", "🟡⚫"),
]

def db():
    connection = sqlite3.connect(DB)
    connection.row_factory = sqlite3.Row
    return connection

def initialize():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS teams(
            id INTEGER PRIMARY KEY, name TEXT UNIQUE, country TEXT, badge TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS matches(
            id INTEGER PRIMARY KEY AUTOINCREMENT, home_id INTEGER, away_id INTEGER,
            competition TEXT, match_date TEXT, match_time TEXT,
            home_score INTEGER, away_score INTEGER, status TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS favorites(
            team_id INTEGER PRIMARY KEY)""")
        if con.execute("SELECT COUNT(*) FROM teams").fetchone()[0] == 0:
            con.executemany("INSERT INTO teams VALUES(?,?,?,?)", SAMPLE_TEAMS)
        if con.execute("SELECT COUNT(*) FROM matches").fetchone()[0] == 0:
            demo_matches = [
                (1, 2, "La Liga", "2026-12-18", "21:00", None, None, "UPCOMING"),
                (3, 1, "La Liga", "2026-12-14", "22:00", 1, 2, "FT"),
                (4, 5, "Premier League", "2026-12-19", "20:30", None, None, "UPCOMING"),
                (6, 4, "Premier League", "2026-12-12", "19:00", 0, 2, "FT"),
                (7, 8, "Bundesliga", "2026-12-20", "18:30", None, None, "UPCOMING"),
                (2, 3, "La Liga", "2026-12-07", "22:00", 2, 2, "FT"),
            ]
            con.executemany("""INSERT INTO matches
                (home_id,away_id,competition,match_date,match_time,home_score,away_score,status)
                VALUES(?,?,?,?,?,?,?,?)""", demo_matches)

def match_query(where="", params=()):
    sql = """SELECT m.*, h.name AS home, h.badge AS home_badge,
             a.name AS away, a.badge AS away_badge
             FROM matches m JOIN teams h ON h.id=m.home_id
             JOIN teams a ON a.id=m.away_id """
    with db() as con:
        return con.execute(sql + where, params).fetchall()

@app.route("/")
def home():
    matches = match_query("ORDER BY CASE WHEN status='UPCOMING' THEN 0 ELSE 1 END, match_date LIMIT 6")
    with db() as con:
        teams = con.execute("SELECT * FROM teams ORDER BY name LIMIT 4").fetchall()
        favorites = con.execute("""SELECT t.* FROM teams t JOIN favorites f
                                   ON t.id=f.team_id ORDER BY t.name""").fetchall()
    return render_template("index.html", matches=matches, teams=teams, favorites=favorites)

@app.route("/matches")
def matches():
    query = request.args.get("q", "").strip()
    where = """WHERE (?='' OR m.competition LIKE ? OR h.name LIKE ? OR a.name LIKE ?)
               ORDER BY m.match_date DESC, m.match_time DESC"""
    rows = match_query(where, (query, f"%{query}%", f"%{query}%", f"%{query}%"))
    return render_template("matches.html", matches=rows, q=query)

@app.route("/teams")
def teams():
    with db() as con:
        rows = con.execute("SELECT * FROM teams ORDER BY name").fetchall()
        favorites = {row["team_id"] for row in con.execute("SELECT team_id FROM favorites")}
    return render_template("teams.html", teams=rows, favorites=favorites)

@app.post("/favorite/<int:team_id>")
def favorite(team_id):
    with db() as con:
        found = con.execute("SELECT 1 FROM favorites WHERE team_id=?", (team_id,)).fetchone()
        if found:
            con.execute("DELETE FROM favorites WHERE team_id=?", (team_id,))
            flash("Jamoa sevimlilardan olib tashlandi.", "info")
        else:
            con.execute("INSERT OR IGNORE INTO favorites VALUES(?)", (team_id,))
            flash("Jamoa sevimlilarga qo‘shildi!", "success")
    return redirect(request.referrer or url_for("teams"))

@app.route("/standings")
def standings():
    # O‘quv loyihasi uchun namunaviy jadval; real vaqt statistikasi emas.
    table = [
        ("Real Madrid", 17, 13, 3, 1, 42, 14, 42),
        ("Barcelona", 17, 12, 3, 2, 39, 18, 39),
        ("Atletico Madrid", 17, 10, 4, 3, 31, 17, 34),
        ("Manchester City", 16, 11, 3, 2, 37, 15, 36),
        ("Liverpool", 16, 10, 4, 2, 35, 17, 34),
        ("Arsenal", 16, 9, 4, 3, 29, 16, 31),
    ]
    return render_template("standings.html", table=table)

@app.route("/about")
def about():
    return render_template("about.html")

if __name__ == "__main__":
    initialize()
    app.run(debug=True)
