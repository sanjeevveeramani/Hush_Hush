import json
import mysql.connector
from mysql.connector import Error
from passlib.context import CryptContext

# Define the password hashing context
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

QUESTIONS_JSON = r"C:\Users\drsub\Documents\Hush Hush Recuriter\behavioral_test_backend\questions.json"
INTERPRETATIONS_JSON = r"C:\Users\drsub\Documents\Hush Hush Recuriter\behavioral_test_backend\interpretations.json"

# New: Default HR user credentials
DEFAULT_HR_USER = "admin"
DEFAULT_HR_PASSWORD = "password123"

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def import_data():
    conn = None
    cursor = None
    try:
        from config import DB_CONFIG
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()

        # Check if tables are empty before inserting to prevent duplicates
        cursor.execute("SELECT COUNT(*) FROM questions")
        if cursor.fetchone()[0] > 0:
            print("✅ Data already populated.")
            return

        conn.commit()

        # Insert questions
        questions_data = load_json(QUESTIONS_JSON)
        for q in questions_data:
            cursor.execute(
                "INSERT INTO questions (scenario, status) VALUES (%s, %s)",
                (q["scenario"], q["status"])
            )
            question_id = cursor.lastrowid
            
            for opt in q["options"]:
                cursor.execute(
                    "INSERT INTO options (question_id, label, text, score) VALUES (%s, %s, %s, %s)",
                    (question_id, opt["label"], opt["text"], opt["score"])
                )

        # Insert interpretations
        interpretations_data = load_json(INTERPRETATIONS_JSON)
        for interp in interpretations_data:
            cursor.execute(
                "INSERT INTO interpretations (min_score, max_score, interpretation_text) VALUES (%s, %s, %s)",
                (interp["min_score"], interp["max_score"], interp["interpretation"])
            )

        # New: Insert default HR user
        hashed_password = pwd_context.hash(DEFAULT_HR_PASSWORD)
        cursor.execute(
            "INSERT INTO hr_users (username, password) VALUES (%s, %s)",
            (DEFAULT_HR_USER, hashed_password)
        )

        conn.commit()
        print("✅ Data import completed successfully! Default HR user created: admin / password123")

    except Error as e:
        print(f"Error during import: {e}")
        if conn and conn.is_connected():
            conn.rollback()
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

if __name__ == "__main__":
    import_data()