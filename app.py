from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "your_secret_key"  # استخدم مفتاح سري قوي في الإنتاج

tasks = []

# يمكنك وضع هذا في ملف منفصل مثل create_db.py وتشغيله مرة واحدة فقط
conn = sqlite3.connect('users.db')
c = conn.cursor()
c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
''')
conn.commit()
conn.close()

@app.route("/")
def root():
    return redirect(url_for("login"))

@app.route("/select_date", methods=["GET", "POST"])
def select_date():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    username = session.get("username")
    # عرض الأيام الخاصة بالمستخدم فقط
    days = sorted({task["date"] for task in tasks if task["username"] == username}, reverse=True)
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
        tasks.append({
            "username": username,  # ربط المهمة بالمستخدم
            "title": title,
            "date": selected_date,
            "start_time": start_time,
            "end_time": end_time,
            "done": False
        })
        return redirect(url_for("tasks_view"))
    # عرض المهام الخاصة بالمستخدم والتاريخ فقط
    filtered_tasks = [task for task in tasks if task["date"] == selected_date and task["username"] == username]
    filtered_tasks.sort(key=lambda x: x["start_time"])
    return render_template("tasks.html", tasks=filtered_tasks, selected_date=selected_date)

@app.route("/tasks/done/<int:task_id>")
def mark_done(task_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    selected_date = session.get("selected_date")
    # ابحث عن المهمة في قائمة المهام الخاصة بالتاريخ المختار فقط
    filtered_tasks = [task for task in tasks if task["date"] == selected_date]
    if 0 <= task_id < len(filtered_tasks):
        # عدّل المهمة الأصلية في القائمة الكاملة
        original_task = filtered_tasks[task_id]
        for t in tasks:
            if t is original_task:
                t["done"] = True
                break
    return redirect(url_for("tasks_view"))

@app.route("/tasks/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    selected_date = session.get("selected_date")
    username = session.get("username")
    filtered_tasks = [task for task in tasks if task["date"] == selected_date and task["username"] == username]
    if 0 <= task_id < len(filtered_tasks):
        original_task = filtered_tasks[task_id]
        tasks.remove(original_task)
    return redirect(url_for("tasks_view"))

@app.route("/tasks/edit/<int:task_id>", methods=["GET", "POST"])
def edit_task(task_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    selected_date = session.get("selected_date")
    username = session.get("username")
    filtered_tasks = [task for task in tasks if task["date"] == selected_date and task["username"] == username]
    if not (0 <= task_id < len(filtered_tasks)):
        return redirect(url_for("tasks_view"))
    task = filtered_tasks[task_id]
    if request.method == "POST":
        task["title"] = request.form["title"]
        task["start_time"] = request.form["start_time"]
        task["end_time"] = request.form["end_time"]
        return redirect(url_for("tasks_view"))
    return render_template("edit_task.html", task=task, task_id=task_id)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        hashed_password = generate_password_hash(password)
        try:
            conn = sqlite3.connect('users.db')
            c = conn.cursor()
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hashed_password))
            conn.commit()
            conn.close()
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            error = "اسم المستخدم مستخدم بالفعل"
    return render_template("register.html", error=error)

if __name__ == "__main__":
    app.run(debug=True)