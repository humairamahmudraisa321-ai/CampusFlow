"""CampusFlow web UI (Flask).
Run: python app.py -> http://127.0.0.1:5000
"""

import csv
import os

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    send_file,
    flash
)

import config

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database import get_db, init_db

from data_loader import load_problem, _read
from main import solve
from output import grid, export_csv, slot_rows


app = Flask(__name__)

app.secret_key = os.environ.get(
    "CAMPUSFLOW_SECRET_KEY",
    "development-only-change-this"
)

DATA = "data"


# ---------- Initialize Database ----------

init_db()

STATE = {
    "result": None,
    "problem": None,
    "settings": {
        "pop": config.POP_SIZE,
        "gens": config.GENERATIONS,
        "mut": config.MUTATION_RATE,
        "hybrid": True
    }
}


# ---------- Login Check ----------

def logged_in():
    return "user" in session


# ---------- Page Protection ----------

@app.before_request
def guard():

    allowed = (
        "login",
        "signup",
        "static"
    )

    if request.endpoint not in allowed and not logged_in():
        return redirect(url_for("login"))


# ---------- Login ----------

@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():

    if logged_in():
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if not user or not check_password_hash(
            user["password_hash"], password
        ):
            flash("Invalid email or password.")
            return render_template("login.html")

        # No email verification required

        session["user"] = user["name"]

        flash("Login successful!")

        return redirect(url_for("dashboard"))

    return render_template("login.html")


# ---------- Logout ----------

@app.route("/logout")
def logout():

    session.clear()

    flash("You have logged out successfully.")

    return redirect(url_for("login"))


# ---------- Sign Up ----------

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if logged_in():
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.")
            return render_template("signup.html")

        if "@" not in email:
            flash("Please enter a valid email.")
            return render_template("signup.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.")
            return render_template("signup.html")

        if password != confirm:
            flash("Passwords do not match.")
            return render_template("signup.html")

        conn = get_db()

        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if existing:
            conn.close()
            flash("Email already registered.")
            return render_template("signup.html")

        password_hash = generate_password_hash(password)

        conn.execute("""
            INSERT INTO users
            (name, email, password_hash, is_verified)
            VALUES (?, ?, ?, 1)
        """, (name, email, password_hash))

        conn.commit()
        conn.close()

        # Automatically log in after registration

        session["user"] = name

        flash("Account created successfully!")

        return redirect(url_for("dashboard"))

    return render_template("signup.html")


# ---------- Dashboard ----------

@app.route("/dashboard")
def dashboard():

    group_rows = _read(f"{DATA}/groups.csv")

    stats = {
        "courses": len(_read(f"{DATA}/courses.csv")),
        "groups": len(group_rows),
        "rooms": len(_read(f"{DATA}/rooms.csv")),
        "teachers": len(_read(f"{DATA}/teachers.csv")),
        "depts": len({r.get("dept") or "General" for r in group_rows})
    }

    # department -> groups and their time slot (for the overview card)
    overview = {}
    for r in group_rows:
        overview.setdefault(r.get("dept") or "General", []).append(
            (r["group_id"], r.get("shift") or config.DEFAULT_SHIFT)
        )

    return render_template(
        "dashboard.html",
        stats=stats,
        overview=overview,
        shifts=config.SHIFTS,
        page="dashboard"
    )


# ---------- Generate Schedule ----------

def read_courses():

    teachers = {
        r["teacher_id"]: r["name"]
        for r in _read(f"{DATA}/teachers.csv")
    }

    rows = _read(f"{DATA}/courses.csv")

    group_info = {
        g["group_id"]: g
        for g in _read(f"{DATA}/groups.csv")
    }

    for r in rows:
        r["teacher_name"] = teachers.get(
            r["teacher_id"],
            r["teacher_id"]
        )
        g = group_info.get(r["group_id"], {})
        r["dept"] = g.get("dept") or "General"
        r["shift"] = g.get("shift") or config.DEFAULT_SHIFT

    return rows, teachers


def write_courses(rows):

    with open(
        f"{DATA}/courses.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        w = csv.DictWriter(
            f,
            fieldnames=[
                "course_id",
                "course_name",
                "teacher_id",
                "group_id",
                "sessions_per_week"
            ]
        )

        w.writeheader()

        for r in rows:
            w.writerow({
                k: r[k]
                for k in w.fieldnames
            })


@app.route("/generate")
def generate():

    courses, teachers = read_courses()

    groups = [
        r["group_id"]
        for r in _read(f"{DATA}/groups.csv")
    ]

    return render_template(
        "generate.html",
        courses=courses,
        teachers=teachers,
        groups=groups,
        days=config.DAYS,
        shifts=config.SHIFTS,
        page="generate"
    )


@app.route("/course/add", methods=["POST"])
def add_course():

    rows, _ = read_courses()

    f = request.form

    if any(r["course_id"] == f["course_id"] for r in rows):

        flash("Course code already exists.")

    else:

        rows.append({
            k: f[k]
            for k in (
                "course_id",
                "course_name",
                "teacher_id",
                "group_id",
                "sessions_per_week"
            )
        })

        write_courses(rows)

    return redirect(url_for("generate"))


@app.route("/course/delete/<cid>")
def delete_course(cid):

    rows, _ = read_courses()

    write_courses([
        r for r in rows
        if r["course_id"] != cid
    ])

    return redirect(url_for("generate"))


@app.route("/optimize", methods=["POST"])
def optimize():

    f = request.form
    s = STATE["settings"]

    n_days = max(1, len(f.getlist("days")))

    use_ga = "use_ga" in f
    use_hc = "use_hc" in f

    if s["hybrid"] is False:
        use_hc = False

    try:

        p = load_problem(DATA, n_days)

    except ValueError as e:

        flash(str(e))

        return redirect(url_for("generate"))

    res = solve(
        p,
        int(s["pop"]),
        int(s["gens"]),
        float(s["mut"]),
        None,
        use_ga,
        use_hc
    )

    start = (
        res["ga_history"][0]
        if res["ga_history"]
        else res["after_ga"]["penalty"]
    )

    res["start_penalty"] = max(start, 1)

    STATE.update(
        result=res,
        problem=p
    )

    return redirect(url_for("timetable"))


# ---------- View Timetable ----------

def score_pct(res):

    """Display score: how much of the starting penalty was removed."""

    return round(
        100 * max(
            0.0,
            1 - res["after_hc"]["penalty"] / res["start_penalty"]
        ),
        1
    )


@app.route("/timetable")
def timetable():

    res = STATE["result"]
    p = STATE["problem"]

    if not res:

        flash("Generate a schedule first.")

        return redirect(url_for("generate"))

    by = request.args.get("by", "group")

    options = {
        "group": list(p.groups),
        "teacher": list(p.teachers.values()),
        "room": [r for r, _ in p.rooms]
    }[by]

    key = request.args.get("key") or options[0]

    cells = grid(
        res["timetable"],
        p,
        by,
        key
    )

    # a group only sees its own time slot; teachers and rooms see the whole 8 AM - 6 PM day
    rows = [
        (i, config.SLOT_LABELS[i])
        for i in slot_rows(p, by, key)
    ]

    group_note = None

    if by == "group":
        info = p.group_info[key]
        group_note = (
            f"{info['dept']} \u00b7 {info['shift']} "
            f"({config.SHIFTS[info['shift']]['label']})"
        )

    return render_template(
        "timetable.html",
        res=res,
        p=p,
        cells=cells,
        by=by,
        key=key,
        options=options,
        days=config.DAYS[:p.n_days],
        rows=rows,
        group_note=group_note,
        score=score_pct(res),
        page="timetable"
    )


@app.route("/download/csv")
def download_csv():

    res = STATE["result"]
    p = STATE["problem"]

    if not res:
        return redirect(url_for("generate"))

    return send_file(
        os.path.abspath(
            export_csv(res["timetable"], p)
        ),
        as_attachment=True
    )


# ---------- Analytics ----------

def polyline(values, w=420, h=160, vmax=None):

    if not values:
        return ""

    vmax = vmax or max(values) or 1

    n = max(len(values) - 1, 1)

    return " ".join(
        f"{i * w / n:.1f},{h - (min(v, vmax) / vmax) * h:.1f}"
        for i, v in enumerate(values)
    )


@app.route("/analytics")
def analytics():

    res = STATE["result"]
    p = STATE["problem"]

    if not res:

        flash("Generate a schedule first.")

        return redirect(url_for("generate"))

    tt = res["timetable"]

    util = round(
        100 * sum(
            s.students / p.rooms[g[0]][1]
            for s, g in zip(p.sessions, tt)
        ) / len(tt)
    )

    vmax = res["start_penalty"]

    return render_template(
        "analytics.html",
        res=res,
        score=score_pct(res),
        util=util,
        ga_line=polyline(
            res["ga_history"],
            vmax=vmax
        ),
        hc_line=polyline(
            res["hc_history"],
            vmax=vmax
        ),
        conflicts=res["after_hc"]["hard_total"],
        gaps=res["after_hc"]["soft"]["gaps"],
        ga_pen=res["after_ga"]["penalty"],
        hc_pen=res["after_hc"]["penalty"],
        page="analytics"
    )


# ---------- Settings / About ----------

@app.route("/settings", methods=["GET", "POST"])
def settings():

    s = STATE["settings"]

    if request.method == "POST":

        s["pop"] = int(request.form["pop"])
        s["gens"] = int(request.form["gens"])

        s["mut"] = float(request.form["mut"])
        s["hybrid"] = "hybrid" in request.form

        flash("Settings saved.")

        return redirect(url_for("settings"))

    return render_template(
        "settings.html",
        s=s,
        page="settings"
    )


@app.route("/about")
def about():

    return render_template(
        "settings.html",
        s=STATE["settings"],
        page="about"
    )


# ---------- Run Application ----------

if __name__ == "__main__":

    app.run(debug=True)