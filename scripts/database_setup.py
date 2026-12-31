#!/usr/bin/env python3
"""
Database setup script for FaceThree application.
Creates necessary database and tables using PyMySQL.
"""

import os
import sys
import pymysql
from pymysql import Error

# Add project root to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.config.config import DB_CONFIG


def create_database():
    """Create the database and required tables if they don't exist."""
    conn = None
    cursor = None
    try:
        # Connect to MySQL server without specifying the database first
        conn = pymysql.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG.get('port', 3306),
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )
        cursor = conn.cursor()

        db_name = DB_CONFIG['database']
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}`")
        print(f"Database '{db_name}' ready.")

        cursor.execute(f"USE `{db_name}`")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                face_image MEDIUMBLOB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_name (name),
                INDEX idx_created_at (created_at)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS face_encodings (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                encoding BLOB NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                INDEX idx_user_id (user_id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_name (name)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                event_id INT NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
                INDEX idx_user_event (user_id, event_id),
                INDEX idx_timestamp (timestamp)
            )
        """)

        conn.commit()
        print("Tables created successfully.")

    except Error as e:
        print(f"Error: {e}")
        sys.exit(1)

    finally:
        if cursor:
            cursor.close()
        if conn and conn.open:
            conn.close()
            print("Database connection closed.")


if __name__ == "__main__":
    create_database()
