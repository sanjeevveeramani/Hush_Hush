import os
import json
import hashlib
import smtplib
from email.mime.text import MIMEText
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
from sandbox_runner import run_in_sandbox

load_dotenv()
DB_URL = os.getenv("DB_URL")
EXAM_DURATION_MIN = int(os.getenv("EXAM_DURATION_MIN", 60))
SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "super-secret-key")
MAIL_SERVER = os.getenv("MAIL_SERVER")
MAIL_PORT = int(os.getenv("MAIL_PORT", 2525))
MAIL_USERNAME = os.getenv("MAIL_USERNAME")
MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
MAIL_DEFAULT_SENDER_NAME = os.getenv("MAIL_DEFAULT_SENDER_NAME", "HR Team")
MAIL_DEFAULT_SENDER_EMAIL = os.getenv("MAIL_DEFAULT_SENDER_EMAIL", "hr@example.com")

app = Flask(__name__)
app.secret_key = SECRET_KEY
ENGINE = create_engine(DB_URL, pool_pre_ping=True)


def send_email(to_email, subject, body):
    msg = MIMEText(body, "plain")
    msg["Subject"] = subject
    msg["From"] = f"{MAIL_DEFAULT_SENDER_NAME} <{MAIL_DEFAULT_SENDER_EMAIL}>"
    msg["To"] = to_email
    try:
        with smtplib.SMTP(MAIL_SERVER, MAIL_PORT) as server:
            server.login(MAIL_USERNAME, MAIL_PASSWORD)
            server.sendmail(MAIL_DEFAULT_SENDER_EMAIL, [to_email], msg.as_string())
        print(f"📧 Email sent successfully to {to_email}: {subject}")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")


def seed_initial_data():
    stmts = [
        """CREATE TABLE IF NOT EXISTS exam_passwords (
               id INT PRIMARY KEY AUTO_INCREMENT,
               exam_password VARCHAR(255) UNIQUE,
               is_used BOOLEAN DEFAULT FALSE
           )""",
        """CREATE TABLE IF NOT EXISTS students (
               id INT PRIMARY KEY AUTO_INCREMENT,
               name VARCHAR(255),
               email VARCHAR(255),
               exam_password_id INT,
               started_at DATETIME,
               FOREIGN KEY (exam_password_id) REFERENCES exam_passwords(id)
           )""",
        """CREATE TABLE IF NOT EXISTS questions (
               id INT PRIMARY KEY AUTO_INCREMENT,
               title VARCHAR(255),
               description TEXT,
               examples TEXT,
               tests JSON
           )""",
        """CREATE TABLE IF NOT EXISTS submissions (
               id INT PRIMARY KEY AUTO_INCREMENT,
               student_id INT,
               question_id INT,
               language VARCHAR(50),
               submitted_code MEDIUMTEXT,
               status ENUM('submitted','evaluated') DEFAULT 'submitted',
               stdout MEDIUMTEXT,
               stderr MEDIUMTEXT,
               passed_count INT DEFAULT 0,
               total_tests INT DEFAULT 0,
               submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
               FOREIGN KEY (student_id) REFERENCES students(id),
               FOREIGN KEY (question_id) REFERENCES questions(id)
           )""",
        """CREATE TABLE IF NOT EXISTS hr_users (
               id INT PRIMARY KEY AUTO_INCREMENT,
               username VARCHAR(255) UNIQUE,
               password VARCHAR(255),
               password_hash VARCHAR(255)
           )"""
    ]
    with ENGINE.begin() as conn:
        for stmt in stmts:
            conn.execute(text(stmt))
        for i in range(1, 101):
            pwd = f"PASS{i:03d}"
            conn.execute(text(
                "INSERT IGNORE INTO exam_passwords (exam_password) VALUES (:p)"
            ), {"p": pwd})
        admin_pass = "admin123"
        admin_hash = hashlib.sha256(admin_pass.encode()).hexdigest()
        conn.execute(text("""
            INSERT IGNORE INTO hr_users (id, username, password, password_hash)
            VALUES (1, 'admin', :p, :h)
        """), {"p": admin_pass, "h": admin_hash})
        questions = [
            (1, 'Prime Check', 'Read an integer n; print true if n is prime else false.',
             'Input: 7 → Output: true; Input: 8 → Output: false',
             '[{"input":"7","expected":"true"},{"input":"8","expected":"false"}]'),
            (2, 'Sum of List', 'Read a list of numbers (comma-separated), output their sum.',
             'Input: 1,2,3 → Output: 6',
             '[{"input":"1,2,3","expected":"6"},{"input":"10,20","expected":"30"}]'),
            (3, 'Mean of List', 'Read a list of numbers, output their mean (rounded to 2 decimals).',
             'Input: 1,2,3 → Output: 2.00',
             '[{"input":"1,2,3","expected":"2.00"},{"input":"5,10","expected":"7.50"}]'),
            (4, 'Median of List', 'Read a list of numbers, output the median.',
             'Input: 1,2,3 → Output: 2',
             '[{"input":"1,2,3","expected":"2"},{"input":"2,4,6,8","expected":"5"}]'),
            (5, 'Mode of List', 'Read a list of numbers, output the mode (most frequent number).',
             'Input: 1,1,2,3 → Output: 1',
             '[{"input":"2,2,3,3,3,4","expected":"3"}]'),
            (6, 'Standard Deviation', 'Read a list of numbers, output the population std dev (2 decimals).',
             'Input: 1,2,3 → Output: 0.82',
             '[{"input":"1,2,3","expected":"0.82"},{"input":"5,5,5","expected":"0.00"}]'),
            (7, 'Count Missing Values', 'Read a list with NA values, output the count of NA.',
             'Input: 1,NA,2,NA → Output: 2',
             '[{"input":"1,NA,2,NA","expected":"2"},{"input":"NA,NA","expected":"2"}]'),
            (8, 'Linear Regression Prediction', 'Given slope=2 and intercept=3, read x, output y=2x+3.',
             'Input: 5 → Output: 13',
             '[{"input":"5","expected":"13"},{"input":"10","expected":"23"}]'),
            (9, 'Word Count', 'Read a sentence, output number of words.',
             'Input: I love data science → Output: 4',
             '[{"input":"I love data science","expected":"4"},{"input":"Hello world","expected":"2"}]'),
            (10, 'Unique Values', 'Read a list, output number of unique values.',
             'Input: 1,2,2,3 → Output: 3',
             '[{"input":"1,2,2,3","expected":"3"},{"input":"5,5,5","expected":"1"}]')
        ]
        for q in questions:
            conn.execute(text("""
                INSERT IGNORE INTO questions (id, title, description, examples, tests)
                VALUES (:id,:title,:desc,:ex,:tests)
            """), {"id": q[0], "title": q[1], "desc": q[2], "ex": q[3], "tests": q[4]})


@app.route("/")
def home():
    return render_template("login.html")


@app.route("/student_login", methods=["POST"])
def student_login():
    password = request.form.get("password")
    if not password:
        flash("❌ Please enter exam password", "error")
        return redirect(url_for("home"))
    with ENGINE.begin() as conn:
        row = conn.execute(
            text("SELECT id, is_used FROM exam_passwords WHERE exam_password=:p"),
            {"p": password}
        ).fetchone()
    if row and not row.is_used:
        session["exam_password_id"] = row.id
        with ENGINE.begin() as conn:
            conn.execute(
                text("UPDATE exam_passwords SET is_used=TRUE WHERE id=:i"),
                {"i": row.id}
            )
        return redirect(url_for("identify"))
    else:
        flash("❌ Invalid or already used exam password", "error")
        return redirect(url_for("home"))


@app.route("/hr_login", methods=["POST"])
def hr_login():
    username = request.form.get("username")
    password = request.form.get("password")
    if not username or not password:
        flash("❌ Please enter both username and password", "error")
        return redirect(url_for("home"))
    with ENGINE.begin() as conn:
        row = conn.execute(
            text("SELECT id, username, password, password_hash FROM hr_users WHERE username=:u"),
            {"u": username}
        ).fetchone()
    if row:
        if row.password and password == row.password:
            session["hr_id"] = row.id
            return redirect(url_for("hr_dashboard"))
        if row.password_hash:
            hashed = hashlib.sha256(password.encode()).hexdigest()
            if hashed == row.password_hash:
                session["hr_id"] = row.id
                return redirect(url_for("hr_dashboard"))
    flash("❌ Invalid HR credentials", "error")
    return redirect(url_for("home"))


@app.route("/identify", methods=["GET", "POST"])
def identify():
    if "exam_password_id" not in session:
        return redirect(url_for("home"))
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        with ENGINE.begin() as conn:
            r = conn.execute(
                text("INSERT INTO students(name,email,exam_password_id,started_at) VALUES(:n,:e,:ep,UTC_TIMESTAMP())"),
                {"n": name, "e": email, "ep": session["exam_password_id"]}
            )
            session["student_id"] = r.lastrowid
        return redirect(url_for("exam"))
    return render_template("student_identify.html")


@app.route("/exam")
def exam():
    if "student_id" not in session:
        return redirect(url_for("home"))
    with ENGINE.begin() as conn:
        rows = conn.execute(text("SELECT * FROM questions ORDER BY RAND() LIMIT 3")).mappings().all()
    remaining_seconds = EXAM_DURATION_MIN * 60
    return render_template("student_exam.html", questions=rows, remaining_seconds=remaining_seconds)


@app.post("/run/<int:question_id>")
def run_code(question_id):
    code = request.form["code"]
    with ENGINE.begin() as conn:
        q = conn.execute(text("SELECT tests FROM questions WHERE id=:id"), {"id": question_id}).fetchone()
    tests = json.loads(q.tests)
    results = []
    for idx, t in enumerate(tests, start=1):
        output, error = run_in_sandbox(code, t["input"])
        results.append({
            "test": idx,
            "input": t["input"],
            "expected": t["expected"],
            "stdout": output.strip(),
            "stderr": error.strip(),
            "status": "Passed" if output.strip() == str(t["expected"]) else "Failed"
        })
    return jsonify(results)


@app.post("/submit/<int:question_id>")
def submit_answer(question_id):
    if "student_id" not in session:
        return redirect(url_for("home"))
    code = request.form["code"]
    language = "python"
    with ENGINE.begin() as conn:
        q = conn.execute(text("SELECT tests FROM questions WHERE id=:id"), {"id": question_id}).fetchone()
    tests = json.loads(q.tests)
    passed_count = 0
    total_tests = len(tests)
    for t in tests:
        output, error = run_in_sandbox(code, t["input"])
        if output.strip() == str(t["expected"]):
            passed_count += 1
    question_passed = 1 if passed_count == total_tests else 0
    with ENGINE.begin() as conn:
        conn.execute(text("""
            INSERT INTO submissions(student_id, question_id, language, submitted_code, status, stdout, stderr, passed_count, total_tests)
            VALUES (:s,:q,:l,:c,'evaluated','','',:p,:t)
        """), {"s": session["student_id"], "q": question_id, "l": language, "c": code, "p": question_passed, "t": total_tests})
    return jsonify({"success": True, "passed": question_passed, "total": total_tests})


@app.route("/finish")
def finish():
    if "student_id" not in session:
        return redirect(url_for("home"))
    return render_template("finish.html")


@app.route("/hr_dashboard")
def hr_dashboard():
    if "hr_id" not in session:
        return redirect(url_for("home"))
    with ENGINE.begin() as conn:
        rows = conn.execute(text("""
            SELECT s.id, s.name, s.email,
                   ep.exam_password AS pass_key,
                   COUNT(sub.id) as submissions,
                   SUM(sub.passed_count) as passed,
                   MAX(sub.submitted_at) as last_submitted
            FROM students s
            LEFT JOIN exam_passwords ep ON s.exam_password_id = ep.id
            LEFT JOIN submissions sub ON sub.student_id = s.id
            GROUP BY s.id, s.name, s.email, ep.exam_password
        """)).mappings().all()
    return render_template("hr_dashboard.html", students=rows)


@app.post("/schedule_interview/<int:student_id>")
def schedule_interview(student_id):
    date = request.form["date"]
    time = request.form["time"]
    location = request.form["location"]
    with ENGINE.begin() as conn:
        student = conn.execute(text("SELECT name,email FROM students WHERE id=:id"), {"id": student_id}).fetchone()
    if student:
        subject = "Interview Scheduled"
        body = f"""
Hello {student.name},

Your interview has been scheduled.

📅 Date: {date}  
⏰ Time: {time}  
📍 Location: {location}  

Please be on time. Good luck!

Best regards,  
HR Team
"""
        send_email(student.email, subject, body)
        flash(f"✅ Interview scheduled for {student.name} and email sent", "success")
    return redirect(url_for("hr_dashboard"))


@app.post("/mark_selected/<int:student_id>")
def mark_selected(student_id):
    with ENGINE.begin() as conn:
        student = conn.execute(text("SELECT name,email FROM students WHERE id=:id"), {"id": student_id}).fetchone()
    if student:
        subject = "Selection Result"
        body = f"""
Hello {student.name},

🎉 Congratulations! You have been selected.  
Further details will be provided shortly.

Best regards,  
HR Team
"""
        send_email(student.email, subject, body)
        flash(f"✅ {student.name} marked as selected and email sent", "success")
    return redirect(url_for("hr_dashboard"))


if __name__ == "__main__":
    seed_initial_data()
    app.run(debug=True)














































