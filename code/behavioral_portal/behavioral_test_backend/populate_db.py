import json
import mysql.connector
from config import DB_CONFIG

# Ensure your database is running and created before running this script.

def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"Error connecting to database: {err}")
        return None

def populate_questions_from_json(file_path):
    conn = get_db_connection()
    if not conn:
        return
    
    cursor = conn.cursor()
    
    try:
        # Read the JSON file
        with open(file_path, 'r') as f:
            questions_data = json.load(f)

        for q_data in questions_data:
            # Insert question
            cursor.execute(
                "INSERT INTO questions (scenario, status) VALUES (%s, %s)",
                (q_data['scenario'], q_data['status'])
            )
            question_id = cursor.lastrowid
            
            # Insert options
            for o_data in q_data['options']:
                cursor.execute(
                    "INSERT INTO options (question_id, label, text, score) VALUES (%s, %s, %s, %s)",
                    (question_id, o_data['label'], o_data['text'], o_data['score'])
                )
        
        conn.commit()
        print("Database populated successfully!")
        
    except mysql.connector.Error as err:
        print(f"Error populating database: {err}")
        conn.rollback()
    except FileNotFoundError:
        print(f"Error: The file {file_path} was not found.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        conn.rollback()
        
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    populate_questions_from_json("questions.json")
