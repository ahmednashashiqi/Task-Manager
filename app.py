from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)
app.secret_key = "your_secret_key"  # استخدم مفتاح سري قوي في الإنتاج
app.config['UPLOAD_FOLDER'] = 'uploads/'  # تأكد من إنشاء هذا المجلد

# تأكد من وجود قاعدة البيانات وجدول المهام
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            title TEXT NOT NULL,
            date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            done INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

init_db()

@app.route("/")
def root():
    return redirect(url_for("login"))

@app.route("/select_date", methods=["GET", "POST"])
def select_date():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    username = session.get("username")
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT DISTINCT date FROM tasks WHERE username = ? ORDER BY date DESC", (username,))
    days = [row[0] for row in c.fetchall()]
    conn.close()
    if request.method == "POST":
        session["selected_date"] = request.form["date"]
        return redirect(url_for("tasks_view"))
    return render_template("select_date.html", days=days)

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute("SELECT password FROM users WHERE username = ?", (username,))
        row = c.fetchone()
        conn.close()
        if row and check_password_hash(row[0], password):
            session["logged_in"] = True
            session["username"] = username
            return redirect(url_for("select_date"))
        else:
            error = "اسم المستخدم أو كلمة المرور غير صحيحة"
    return render_template("login.html", error=error)

@app.route("/tasks", methods=["GET", "POST"])
def tasks_view():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    selected_date = session.get("selected_date")
    username = session.get("username")
    if not selected_date:
        return redirect(url_for("select_date"))
    if request.method == "POST":
        title = request.form["title"]
        start_time = request.form["start_time"]
        end_time = request.form["end_time"]
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute(
            "INSERT INTO tasks (username, title, date, start_time, end_time, done) VALUES (?, ?, ?, ?, ?, 0)",
            (username, title, selected_date, start_time, end_time)
        )
        conn.commit()
        conn.close()
        return redirect(url_for("tasks_view"))
    # جلب المهام من قاعدة البيانات
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute(
        "SELECT id, title, start_time, end_time, done FROM tasks WHERE username=? AND date=? ORDER BY start_time",
        (username, selected_date)
    )
    tasks = [
        {"id": row[0], "title": row[1], "start_time": row[2], "end_time": row[3], "done": bool(row[4])}
        for row in c.fetchall()
    ]
    conn.close()
    return render_template("tasks.html", tasks=tasks, selected_date=selected_date)

@app.route("/tasks/done/<int:task_id>")
def mark_done(task_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    username = session.get("username")
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("UPDATE tasks SET done=1 WHERE id=? AND username=?", (task_id, username))
    conn.commit()
    conn.close()
    return redirect(url_for("tasks_view"))

@app.route("/tasks/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    username = session.get("username")
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("DELETE FROM tasks WHERE id=? AND username=?", (task_id, username))
    conn.commit()
    conn.close()
    return redirect(url_for("tasks_view"))

@app.route("/tasks/edit/<int:task_id>", methods=["GET", "POST"])
def edit_task(task_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    username = session.get("username")
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    if request.method == "POST":
        title = request.form["title"]
        start_time = request.form["start_time"]
        end_time = request.form["end_time"]
        c.execute(
            "UPDATE tasks SET title=?, start_time=?, end_time=? WHERE id=? AND username=?",
            (title, start_time, end_time, task_id, username)
        )
        conn.commit()
        conn.close()
        return redirect(url_for("tasks_view"))
    c.execute("SELECT title, start_time, end_time FROM tasks WHERE id=? AND username=?", (task_id, username))
    row = c.fetchone()
    conn.close()
    if not row:
        return redirect(url_for("tasks_view"))
    task = {"id": task_id, "title": row[0], "start_time": row[1], "end_time": row[2]}
    return render_template("edit_task.html", task=task, task_id=task_id)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        full_name = request.form["full_name"]
        email = request.form["email"]
        username = request.form["username"]
        password = request.form["password"]
        hashed_password = generate_password_hash(password)
        try:
            conn = sqlite3.connect('users.db')
            c = conn.cursor()
            c.execute(
                "INSERT INTO users (full_name, email, username, password) VALUES (?, ?, ?, ?)",
                (full_name, email, username, hashed_password)
            )
            conn.commit()
            conn.close()
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            error = "اسم المستخدم أو البريد الإلكتروني مستخدم بالفعل"
    return render_template("register.html", error=error)

@app.route("/profile", methods=["GET", "POST"])
def profile():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    if request.method == "POST":
        file = request.files.get("profile_img")
        if file and file.filename:
            ext = file.filename.rsplit('.', 1)[-1].lower()
            if ext in ["jpg", "jpeg", "png", "gif"]:
                filename = f"{session['username']}_profile.{ext}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                session['profile_img'] = filename
                flash("تم رفع الصورة بنجاح")
            else:
                flash("الرجاء رفع صورة بصيغة jpg أو png أو gif فقط")
        else:
            flash("لم يتم اختيار صورة")
        return redirect(url_for("profile"))
    return render_template("profile.html")



if __name__ == "__main__":
    app.run(debug=True)

import sqlite3
conn = sqlite3.connect('users.db')
c = conn.cursor()
# إضافة الأعمدة إذا لم تكن موجودة
try:
    c.execute("ALTER TABLE users ADD COLUMN full_name TEXT")
except:
    pass
try:
    c.execute("ALTER TABLE users ADD COLUMN email TEXT")
except:
    pass
conn.commit()
conn.close()