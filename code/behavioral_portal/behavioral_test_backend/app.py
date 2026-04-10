import os
import json
import mysql.connector
from flask import Flask, jsonify, request, session
from flask_cors import CORS
from passlib.hash import pbkdf2_sha256
from functools import wraps
import traceback
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# sys.path.insert(0,r"C:\Users\drsub\Documents\Hush Hush Recuriter\behavioral_test_backend")
# from config import DB_CONFIG, EMAIL_ADDRESS, EMAIL_PASSWORD, PASSING_SCORE
# To make this file self-contained, I'll use environment variables directly
DB_CONFIG = {
    'host': os.getenv('DB_HOST'),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'),
    'database': os.getenv('DB_NAME')
}
EMAIL_ADDRESS = os.getenv('EMAIL_ADDRESS')
EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD')
PASSING_SCORE = int(os.getenv('PASSING_SCORE'))


print("DEBUG: DB_CONFIG loaded:", DB_CONFIG)
print("DEBUG: EMAIL_ADDRESS loaded:", EMAIL_ADDRESS)
print("DEBUG: PASSING_SCORE loaded:", PASSING_SCORE)
# -------------------------
# App Config
# -------------------------
app = Flask(__name__)
app.secret_key = "super_secret_key" # change in production
CORS(app)

# === Mailtrap SMTP credentials ===
MAILTRAP_HOST = "sandbox.smtp.mailtrap.io"
MAILTRAP_PORT = 587  # or 2525
MAILTRAP_USER = ""
MAILTRAP_PASS = ""

# ----------------------  EMAIL HELPER  ---------------------- #
def send_email(to_email, subject, body):
    """Send email via SMTP (Gmail example)."""
    sender_email = "hr@example.com"     # Replace with HR/company email
    #sender_password = "cgzg ezoz pcik bhoo"     # Use Gmail app password

    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(MAILTRAP_HOST, MAILTRAP_PORT) as server:
            server.starttls()
            server.login(MAILTRAP_USER, MAILTRAP_PASS)
            server.send_message(msg)
            print(f"Email sent to {to_email}")
    except Exception as e:
        print(f"Error sending email to {to_email}: {e}")


# -------------------------
# DB Helper
# -------------------------
def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"Error connecting to database: {err}")
        return None

# -------------------------
# HR Auth Decorator
# -------------------------
def hr_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "hr_user" not in session:
            return jsonify({"error": "Unauthorized"}), 403
        return f(*args, **kwargs)
    return wrapper

# -------------------------
# HR Authentication
# -------------------------
@app.route("/hr/register", methods=["POST"])
def register_hr():
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500

    if not username or not password:
        return jsonify({"error": "Username and password required"}), 400

    hashed_pw = pbkdf2_sha256.hash(password)
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO hr_users (username, password) VALUES (%s, %s)",
            (username, hashed_pw),
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": "Username already exists"}), 400
    finally:
        cursor.close()
        conn.close()

    return jsonify({"message": "HR user registered successfully"})

@app.route("/hr/login", methods=["POST"])
def login_hr():
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")

    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
        
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM hr_users WHERE username=%s", (username,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if user and pbkdf2_sha256.verify(password, user["password"]):
        session["hr_user"] = user["id"]
        return jsonify({"message": "Login successful"})
    else:
        return jsonify({"error": "Invalid credentials"}), 401


@app.route("/hr/logout", methods=["POST"])
def logout_hr():
    session.pop("hr_user", None)
    return jsonify({"message": "Logged out"})


# -------------------------
# Candidate APIs
# -------------------------
@app.route("/questions", methods=["GET"])
def get_questions():
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500

        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM questions WHERE status='active'")
        questions = cursor.fetchall()
        
        for q in questions:
            cursor.execute(
                "SELECT option_id, label, text, score FROM options WHERE question_id=%s",
                (q["question_id"],),
            )
            q["options"] = cursor.fetchall()

        cursor.close()
        conn.close()
        return jsonify(questions)

    except Exception as e:
        print("Error getting questions:", e)
        traceback.print_exc()
        return jsonify({"error": "Internal Server Error"}), 500


@app.route("/submit", methods=["POST"])
def submit_answers():
    try:
        data = request.get_json()
        candidate = data.get("candidate")
        answers = data.get("answers")

        if not candidate or not candidate.get("name") or not candidate.get("email"):
            return jsonify({"error": "Candidate info missing"}), 400

        if not answers or not isinstance(answers, list):
            return jsonify({"error": "Answers missing"}), 400

        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
        
        cursor = conn.cursor()
        
        # Check if candidate already exists
        cursor.execute("SELECT candidate_id FROM candidates WHERE email=%s", (candidate['email'],))
        existing = cursor.fetchone()
        if existing:
            cursor.close()
            conn.close()
            return jsonify({"error": "You have already submitted the test."}), 400
        
        # Insert candidate
        cursor.execute(
            "INSERT INTO candidates (name, email) VALUES (%s, %s)",
            (candidate["name"], candidate["email"]),
        )
        candidate_id = cursor.lastrowid
        total_score = 0

        # Insert answers
        for ans in answers:
            qid = ans.get("question_id")
            oid = ans.get("option_id")
            if not qid or not oid:
                continue
            
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("SELECT score FROM options WHERE option_id=%s", (oid,))
            score_row = cursor.fetchone()
            
            score = score_row["score"] if score_row else 0
            #score = score_row[0] if score_row else 0
            total_score += score

            cursor.execute(
                "INSERT INTO answers (candidate_id, question_id, option_id, score) VALUES (%s, %s, %s, %s)",
                (candidate_id, qid, oid, score),
            )
            
            
            
            #Get interpretation based on score
            cursor.execute(
               "SELECT interpretation_text FROM interpretations "
               "WHERE %s BETWEEN min_score AND max_score",
               (total_score,)
            )
            
            row = cursor.fetchone()
            interpretation = row["interpretation_text"] if row else "No interpretation available"
            
            # Generate SEQUENTIAL PASSKEY starting from PASS060
            cursor.execute("SELECT pass_key FROM results ORDER BY result_id DESC LIMIT 1")
            last_key_row = cursor.fetchone()

            if last_key_row and last_key_row["pass_key"]:
            # Extract the numeric part after 'PASS'
                last_num = int(last_key_row["pass_key"].replace("PASS", ""))
                next_num = last_num + 1
            else:
                next_num = 60  # Starting number

            pass_key = f"PASS{next_num:03d}"  # Always 3 digits (e.g., PASS060, PASS061)

            #Insert into results table
            cursor.execute(
                "INSERT INTO results (candidate_id, total_score, interpretation_text, pass_key) VALUES (%s, %s, %s, %s)",
                (candidate_id, total_score, interpretation,pass_key)
            )

            conn.commit()
        # Send automatic email based on score
        qualifying_score = 40  # ✅ adjust as needed
        if total_score >= qualifying_score:
            subject = "Congratulations! Next Round Qualification"
            body = (
                f"Dear {candidate['name']},\n\n"
                f"Congratulations! You have been selected for the next round.\n"
                f"Your score: {total_score}\n"
                f"The link for the qualification test is attached below.\n"
                f"Your exam will be held on September 23, 3:00 PM CEST. \n"
                f"Use the pass_key to login to the Qualification test portal\n"
                f"Your unique pass key is: {pass_key}\n\n"
                "{Exam-link}\n"
                "Best of luck!\n\n"
                "- HR Team"
            )
        else:
            subject = "Thank You for Participating"
            body = (
                f"Dear {candidate['name']},\n\n"
                f"Thank you for taking our Behavioral Test.\n"
                f"Your score: {total_score}\n"
                "Unfortunately, you did not qualify for the next round.\n"
                "We wish you the best in your future endeavors.\n\n"
                "- HR Team"
            )

        send_email(candidate["email"], subject, body)

        return jsonify({
            "message": "Submission successful",
            "total_score": total_score,
            "candidate_id": candidate_id,
        })

    except Exception as e:
        print("Error during submission:", e)
        traceback.print_exc()
        return jsonify({"error": "Internal Server Error"}), 500





# -------------------------
# HR CRUD for Questions/Options
# -------------------------
@app.route("/admin/questions", methods=["GET"])
@hr_required
def admin_get_questions():
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM questions")
    questions = cursor.fetchall()
    for q in questions:
        cursor.execute(
            "SELECT option_id, label, text, score FROM options WHERE question_id=%s",
            (q["question_id"],),
        )
        q["options"] = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(questions)


@app.route("/admin/questions", methods=["POST"])
@hr_required
def add_question():
    data = request.get_json()
    scenario = data.get("scenario")
    status = data.get("status", "active")
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO questions (scenario, status) VALUES (%s, %s)",
        (scenario, status),
    )
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Question added"})


@app.route("/admin/questions/<int:qid>", methods=["PUT"])
@hr_required
def update_question(qid):
    data = request.get_json()
    scenario = data.get("scenario")
    status = data.get("status")

    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = conn.cursor()
    cursor.execute(
        "UPDATE questions SET scenario=%s, status=%s WHERE question_id=%s",
        (scenario, status, qid),
    )
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Question updated"})


@app.route("/admin/questions/<int:qid>", methods=["DELETE"])
@hr_required
def delete_question(qid):
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = conn.cursor()
    cursor.execute("DELETE FROM questions WHERE question_id=%s", (qid,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Question deleted"})


@app.route("/admin/questions/<int:qid>/options", methods=["POST"])
@hr_required
def add_option(qid):
    data = request.get_json()
    label = data.get("label")
    text = data.get("text")
    score = data.get("score", 0)

    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
        
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO options (question_id, label, text, score) VALUES (%s, %s, %s, %s)",
        (qid, label, text, score),
    )
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Option added"})


@app.route("/admin/options/<int:oid>", methods=["PUT"])
@hr_required
def update_option(oid):
    data = request.get_json()
    label = data.get("label")
    text = data.get("text")
    score = data.get("score")

    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
        
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE options SET label=%s, text=%s, score=%s WHERE option_id=%s",
        (label, text, score, oid),
    )
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Option updated"})


@app.route("/admin/options/<int:oid>", methods=["DELETE"])
@hr_required
def delete_option(oid):
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = conn.cursor()
    cursor.execute("DELETE FROM options WHERE option_id=%s", (oid,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Option deleted"})


# -------------------------
# HR Candidate Reports
# -------------------------
@app.route("/admin/reports", methods=["GET"])
@hr_required
def get_reports():
    """
    Retrieves a comprehensive report of all candidates' test results.
    The report includes the candidate's name, email, total score, and the
    corresponding behavioral interpretation.
    """
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
        cursor = conn.cursor(dictionary=True)

        query = """
        SELECT 
            c.name,
            c.email,
            SUM(a.score) AS total_score,
            i.interpretation_text
        FROM candidates c
        JOIN answers a ON c.candidate_id = a.candidate_id
        JOIN interpretations i ON SUM(a.score) BETWEEN i.min_score AND i.max_score
        GROUP BY c.candidate_id
        ORDER BY c.submission_date DESC;
        """
        
        cursor.execute(query)
        reports = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(reports), 200
        
    except mysql.connector.Error as err:
        return jsonify({'message': f"Database error: {err}"}), 500
    except Exception as e:
        return jsonify({'message': f"An error occurred: {e}"}), 500


# -------------------------
# HR Interpretation CRUD
# -------------------------
@app.route('/admin/interpretations', methods=['GET'])
@hr_required
def get_interpretations():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM interpretations ORDER BY min_score")
        interpretations = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(interpretations), 200
    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 500

@app.route('/admin/interpretations/add', methods=['POST'])
@hr_required
def add_interpretation():
    try:
        data = request.get_json()
        min_score = data.get('min_score')
        max_score = data.get('max_score')
        interpretation_text = data.get('interpretation_text')

        if not all([min_score, max_score, interpretation_text]):
            return jsonify({"error": "All fields are required"}), 400

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO interpretations (min_score, max_score, interpretation_text) VALUES (%s, %s, %s)",
                       (min_score, max_score, interpretation_text))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"message": "Interpretation added successfully"}), 201
    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 500


# -------------------------
# Run App
# -------------------------
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
