import json
import mysql.connector

# You will need to import your DB_CONFIG from config.py
# Or, if you want to keep this script self-contained, you can define it here.
# For example:
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'behavioral_test'
}

def get_db_connection():
    """Establishes a connection to the database."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"Error connecting to database: {err}")
        return None

def insert_interpretations():
    """Reads interpretations from a JSON file and inserts them into the database."""
    try:
        # Load the JSON data
        with open('interpretations.json', 'r') as f:
            interpretations = json.load(f)

        # Connect to the database
        conn = get_db_connection()
        if not conn:
            return

        cursor = conn.cursor()

        print("Inserting interpretations into the database...")
        
        for interp in interpretations:
            min_score = interp['min_score']
            max_score = interp['max_score']
            text = interp['interpretation_text']

            # Check if the interpretation already exists to prevent duplicates
            cursor.execute("SELECT COUNT(*) FROM interpretations WHERE min_score = %s AND max_score = %s", (min_score, max_score))
            if cursor.fetchone()[0] == 0:
                sql = "INSERT INTO interpretations (min_score, max_score, interpretation_text) VALUES (%s, %s, %s)"
                cursor.execute(sql, (min_score, max_score, text))
                print(f" - Inserted interpretation for score range {min_score}-{max_score}.")
            else:
                print(f" - Interpretation for score range {min_score}-{max_score} already exists. Skipping.")

        conn.commit()
        cursor.close()
        conn.close()
        print("Done. Database successfully updated.")

    except FileNotFoundError:
        print("Error: interpretations.json not found in the same directory.")
    except json.JSONDecodeError:
        print("Error: Could not decode JSON. Please check the file format.")
    except mysql.connector.Error as err:
        print(f"Database error: {err}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == '__main__':
    insert_interpretations()
