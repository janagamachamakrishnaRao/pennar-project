from flask import Flask, render_template, request, redirect, session
from models import *
import yagmail

app = Flask(__name__)
app.secret_key = "secret123"

init_db()

# ================= INTRO PAGE =================

@app.route("/")
def intro():
    return render_template("intro.html")   # 👈 your existing intro page


# ================= LOGIN =================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        # SIMPLE ROLE SYSTEM
        if username == "admin" and password == "admin":
            session["role"] = "admin"
            return redirect("/logs")

        elif username == "guard" and password == "guard":
            session["role"] = "guard"
            return redirect("/entry")

        elif username == "manager" and password == "manager":
            session["role"] = "manager"
            return redirect("/dashboard")

        else:
            return render_template("login.html", error="Invalid credentials")

    return render_template("login.html")


# ================= LOGOUT =================

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ================= ENTRY =================

@app.route("/entry")
def entry():
    if "role" not in session:
        return redirect("/login")

    return render_template("entry.html")


@app.route("/submit", methods=["POST"])
def submit():

    if "role" not in session:
        return redirect("/login")

    entry_type = request.form["entry_type"]
    name = request.form["visitor_name"]
    purpose = request.form["purpose"]
    to_whom = request.form["to_whom"]

    insert_entry(entry_type, name, purpose, to_whom, session["role"])

    return redirect("/logs")


# ================= LOGS =================

@app.route("/logs")
def logs():

    if "role" not in session:
        return redirect("/login")

    search = request.args.get("search", "")

    data = get_all_entries()

    # 🔍 FILTER LOGIC
    if search:
        data = [d for d in data if search.lower() in d[2].lower()]

    total_count = len(data)
    inside_count = len([d for d in data if d[7] is None])

    return render_template(
        "logs.html",
        data=data,
        total_count=total_count,
        inside_count=inside_count,
        search=search   # keep search text
    )


# ================= INSIDE =================

@app.route("/inside")
def inside():

    if "role" not in session:
        return redirect("/login")

    all_data = get_all_entries()

    inside_data = [d for d in all_data if d[7] is None]

    return render_template("inside.html", data=inside_data)


# ================= EXIT =================

@app.route("/exit/<int:id>")
def exit(id):

    if "role" not in session:
        return redirect("/login")

    mark_exit(id)
    return redirect("/logs")


# ================= DASHBOARD (MANAGER) =================

@app.route("/dashboard")
def dashboard():

    if session.get("role") != "manager":
        return redirect("/login")

    data = get_all_entries()   # ✅ required for table

    total, inside, completed, today = get_statistics()

    return render_template(
        "dashboard.html",
        data=data,
        total_count=total,
        inside_count=inside,
        completed_count=completed,
        today_count=today
    )


# ================= EXPORT =================

@app.route("/export_today")
def export_today():

    if "role" not in session:
        return redirect("/login")

    import csv
    from datetime import datetime

    data = get_all_entries()

    filename = f"visitor_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    filepath = f"static/{filename}"

    # CREATE FILE
    with open(filepath, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["ID", "Name", "Purpose", "To", "Time", "Status"])

        for d in data:
            status = "Done" if d[7] is not None else "Inside"
            writer.writerow([d[0], d[2], d[3], d[4], d[6], status])

    # TRY EMAIL (SAFE)
    try:
        import yagmail

        yag = yagmail.SMTP("yourgmail@gmail.com", "your_app_password")

        yag.send(
            to="receiver@gmail.com",
            subject="Visitor Report",
            contents="Attached is the visitor report.",
            attachments=filepath
        )

        print("Email sent successfully")

    except Exception as e:
        print("Email failed:", e)

    # ALWAYS DOWNLOAD FILE
    from flask import send_file
    return send_file(filepath, as_attachment=True)



# ================= RUN =================

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)