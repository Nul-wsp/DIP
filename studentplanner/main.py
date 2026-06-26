import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "studentplanner_secret_key"

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


class User(UserMixin):
    def __init__(self, id, email, password):
        self.id = id
        self.email = email
        self.password = password


@login_manager.user_loader
def load_user(user_id):
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()

    if user:
        return User(user["id"], user["email"], user["password"])
    return None


def create_database():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categorie (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            categorie TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS task (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tasks TEXT NOT NULL,
            categorie_id INTEGER,
            user_id INTEGER,
            FOREIGN KEY (categorie_id) REFERENCES categorie(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM categorie")
    if cursor.fetchone()[0] == 0:
        cursor.executemany(
            "INSERT INTO categorie (categorie) VALUES (?)",
            [("School",), ("Werk",), ("Privé",)]
        )

    conn.commit()
    conn.close()


create_database()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/studentplanner")
def studentplanner():
    return "Welkom bij StudentPlanner"


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/tasks", methods=["GET", "POST"])
@login_required
def tasks():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if request.method == "POST":
        task_text = request.form.get("task")
        categorie_id = request.form.get("categorie_id")

        if task_text and categorie_id:
            cursor.execute(
                "INSERT INTO task (tasks, categorie_id, user_id) VALUES (?, ?, ?)",
                (task_text, categorie_id, current_user.id)
            )
            conn.commit()
            flash("Task toegevoegd!")

        return redirect(url_for("tasks"))

    filter_categorie = request.args.get("categorie")

    cursor.execute("SELECT * FROM categorie")
    categories = cursor.fetchall()

    if filter_categorie:
        cursor.execute("""
            SELECT task.id, task.tasks, categorie.categorie
            FROM task
            JOIN categorie ON task.categorie_id = categorie.id
            WHERE task.user_id = ? AND task.categorie_id = ?
        """, (current_user.id, filter_categorie))
    else:
        cursor.execute("""
            SELECT task.id, task.tasks, categorie.categorie
            FROM task
            JOIN categorie ON task.categorie_id = categorie.id
            WHERE task.user_id = ?
        """, (current_user.id,))

    task_list = cursor.fetchall()
    conn.close()

    return render_template("tasks.html", tasks=task_list, categories=categories)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        hashed_password = generate_password_hash(password)

        try:
            conn = sqlite3.connect("database.db")
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (email, password) VALUES (?, ?)",
                (email, hashed_password)
            )
            conn.commit()
            conn.close()
            flash("Registratie gelukt. Je kunt nu inloggen.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Dit e-mailadres bestaat al.")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        conn = sqlite3.connect("database.db")
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            login_user(User(user["id"], user["email"], user["password"]))
            return redirect(url_for("tasks"))
        else:
            flash("E-mail of wachtwoord is fout.")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Je bent uitgelogd.")
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)