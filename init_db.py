import sqlite3

# Connect and create cursor
connection = sqlite3.connect('crm.db')
cursor = connection.cursor()

# Execute the CREATE TABLE command
cursor.execute("""
    CREATE TABLE customers (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        surname TEXT NOT NULL,
        email TEXT,
        phone TEXT,
        notes TEXT
    );
""")


# Save and close the connection
connection.commit()
connection.close()