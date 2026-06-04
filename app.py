import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename
import mysql.connector

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
UPLOAD_FOLDER = os.path.join(app.root_path, "static", "resumes")
ALLOWED_EXTENSIONS = {"pdf", "doc", "docx"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "password",
    "database": "campus_placement"
}


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def login_required(role=None):
    def wrapper(func):
        def decorated_function(*args, **kwargs):
            if "user_id" not in session or "role" not in session:
                flash("Please log in first.", "warning")
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("Access denied.", "danger")
                return redirect(url_for("home"))
            return func(*args, **kwargs)

        decorated_function.__name__ = func.__name__
        return decorated_function

    return wrapper


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip()
        password = request.form["password"].strip()
        role = request.form["role"]

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        if role == "student":
            cursor.execute("SELECT * FROM students WHERE email=%s AND password=%s", (email, password))
        elif role == "company":
            cursor.execute("SELECT * FROM companies WHERE email=%s AND password=%s", (email, password))
        else:
            cursor.close()
            conn.close()
            flash("Invalid role selected.", "danger")
            return redirect(url_for("login"))

        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user:
            session["user_id"] = user["id"]
            session["role"] = role
            session["name"] = user["name"]
            flash("Login successful.", "success")
            if role == "student":
                return redirect(url_for("student_dashboard"))
            return redirect(url_for("company_dashboard"))

        flash("Invalid email or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("home"))


@app.route("/student/register", methods=["GET", "POST"])
def student_register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip()
        password = request.form["password"].strip()
        course = request.form["course"].strip()
        year = request.form["year"].strip()
        resume = request.files.get("resume")
        resume_path = None

        if resume and allowed_file(resume.filename):
            filename = secure_filename(f"{email}_{resume.filename}")
            resume.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            resume_path = filename

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO students (name, email, password, course, year, resume_path) VALUES (%s, %s, %s, %s, %s, %s)",
            (name, email, password, course, year, resume_path),
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash("Student registered successfully. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("student_register.html")


@app.route("/company/register", methods=["GET", "POST"])
def company_register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip()
        password = request.form["password"].strip()
        website = request.form["website"].strip()
        description = request.form["description"].strip()

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO companies (name, email, password, website, description) VALUES (%s, %s, %s, %s, %s)",
            (name, email, password, website, description),
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash("Company registered successfully. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("company_register.html")


@app.route("/student/dashboard")
@login_required(role="student")
def student_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT j.*, c.name AS company_name FROM jobs j "
        "JOIN companies c ON j.company_id=c.id "
        "WHERE j.deadline >= CURDATE() ORDER BY j.created_at DESC"
    )
    jobs = cursor.fetchall()
    cursor.execute(
        "SELECT a.id, j.title, c.name AS company_name, a.status FROM applications a JOIN jobs j ON a.job_id=j.id JOIN companies c ON j.company_id=c.id WHERE a.student_id=%s",
        (session["user_id"],),
    )
    applications = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("student_dashboard.html", jobs=jobs, applications=applications)


@app.route("/student/jobs/<int:job_id>/apply")
@login_required(role="student")
def apply_job(job_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id FROM applications WHERE student_id=%s AND job_id=%s", (session["user_id"], job_id)
    )
    existing = cursor.fetchone()
    if existing:
        flash("You have already applied for this job.", "warning")
    else:
        cursor.execute(
            "INSERT INTO applications (student_id, job_id, status, applied_at) VALUES (%s, %s, %s, %s)",
            (session["user_id"], job_id, "Applied", datetime.now()),
        )
        conn.commit()
        flash("Application submitted.", "success")
    cursor.close()
    conn.close()
    return redirect(url_for("student_dashboard"))


@app.route("/company/dashboard")
@login_required(role="company")
def company_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM jobs WHERE company_id=%s ORDER BY created_at DESC", (session["user_id"],)
    )
    jobs = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("company_dashboard.html", jobs=jobs)


@app.route("/company/post-job", methods=["GET", "POST"])
@login_required(role="company")
def post_job():
    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form["description"].strip()
        location = request.form["location"].strip()
        salary = request.form["salary"].strip()
        deadline = request.form["deadline"].strip()

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO jobs (company_id, title, description, location, salary, deadline, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (session["user_id"], title, description, location, salary, deadline, datetime.now()),
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash("Job posted successfully.", "success")
        return redirect(url_for("company_dashboard"))

    return render_template("post_job.html")


@app.route("/company/job/<int:job_id>/applications")
@login_required(role="company")
def view_applications(job_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT id FROM jobs WHERE id=%s AND company_id=%s", (job_id, session["user_id"])
    )
    job = cursor.fetchone()
    if not job:
        cursor.close()
        conn.close()
        flash("Job not found or access denied.", "danger")
        return redirect(url_for("company_dashboard"))

    cursor.execute(
        "SELECT a.id, s.name AS student_name, s.email, s.course, s.year, a.status, a.applied_at, s.resume_path FROM applications a "
        "JOIN students s ON a.student_id=s.id WHERE a.job_id=%s",
        (job_id,),
    )
    applications = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("applications.html", applications=applications)


@app.route("/student/profile")
@login_required(role="student")
def student_profile():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM students WHERE id=%s", (session["user_id"],))
    student = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template("profile.html", student=student)


if __name__ == "__main__":
    app.run(debug=True)
