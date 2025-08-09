from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = "your_secret_key"  # استخدم مفتاح سري قوي في الإنتاج

tasks = []

@app.route("/")
def root():
    return redirect(url_for("login"))

@app.route("/select_date", methods=["GET", "POST"])
def select_date():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    days = sorted({task["date"] for task in tasks}, reverse=True)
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
        if username == "admin" and password == "1234":
            session["logged_in"] = True
            return redirect(url_for("select_date"))
        else:
            error = "اسم المستخدم أو كلمة المرور غير صحيحة"
    return render_template("login.html", error=error)

@app.route("/tasks", methods=["GET", "POST"])
def tasks_view():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    selected_date = session.get("selected_date")
    if not selected_date:
        return redirect(url_for("select_date"))
    if request.method == "POST":
        title = request.form["title"]
        start_time = request.form["start_time"]
        end_time = request.form["end_time"]
        tasks.append({
            "title": title,
            "date": selected_date,
            "start_time": start_time,
            "end_time": end_time,
            "done": False
        })
        return redirect(url_for("tasks_view"))
    # ترتيب المهام حسب وقت البداية
    filtered_tasks = [task for task in tasks if task["date"] == selected_date]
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
    filtered_tasks = [task for task in tasks if task["date"] == selected_date]
    if 0 <= task_id < len(filtered_tasks):
        original_task = filtered_tasks[task_id]
        tasks.remove(original_task)
    return redirect(url_for("tasks_view"))

@app.route("/tasks/edit/<int:task_id>", methods=["GET", "POST"])
def edit_task(task_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    selected_date = session.get("selected_date")
    filtered_tasks = [task for task in tasks if task["date"] == selected_date]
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

if __name__ == "__main__":
    app.run(debug=True)