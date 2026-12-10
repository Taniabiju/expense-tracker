
import os

import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "expense_tracker"),
    "port": int(os.environ.get("DB_PORT", "3306"))
}

def get_connection():
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as error:
        print("Database connection failed:", error)
        return None

if __name__ == "__main__":
    connection = get_connection()

    if connection:
        print("Successfully connected to expense_tracker!")
        print("Database:", connection.database)
        connection.close()
    else:
        print("Connection failed. Check your MySQL settings.")
