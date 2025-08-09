import sqlite3
from flask import Flask, render_template, request, session, redirect, url_for

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # Required for session management

# Database setup
conn = sqlite3.connect('users.db')
c = conn.cursor()

# Create users table if it doesn't exist
c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL,
        username TEXT NOT NULL,
        password TEXT NOT NULL
    )
''')

# Create tasks table if it doesn't exist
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

@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        full_name = request.form.get("full_name")
        email = request.form.get("email")
        username = request.form.get("username")
        password = request.form.get("password")
        
        if not (full_name and email and username and password):
            error = "جميع الحقول مطلوبة."
        else:
            conn = sqlite3.connect('users.db')
            c = conn.cursor()
            try:
                c.execute("INSERT INTO users (full_name, email, username, password) VALUES (?, ?, ?, ?)",
                          (full_name, email, username, password))
                conn.commit()
                return "تم التسجيل بنجاح!"
            except Exception as e:
                error = f"حدث خطأ: {e}"
            finally:
                conn.close()
            
    return render_template("register.html", error=error)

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

@app.route('/upload_profile_img', methods=['POST'])
def upload_profile_img():
    # ...your code...