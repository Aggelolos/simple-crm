
from app import get_db_connection, hash_md5_for_project
import sqlite3

USERNAME = 'admin'
PASSWORD = 'testpass123'
ROLE = 'admin'

def create_admin():
    db = get_db_connection()
    
    # Generate the hash using the project's logic
    hashed_password = hash_md5_for_project(USERNAME, PASSWORD)
    
    try:
        # Insert the user into the database
        db.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (USERNAME, hashed_password, ROLE)
        )
        db.commit()
        print(f"Success: Admin user '{USERNAME}' created.")
    
    except sqlite3.IntegrityError:
        print(f"Warning: User '{USERNAME}' already exists.")
        
    finally:
        db.close()

if __name__ == '__main__':
    create_admin()