
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash

# Database location
BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
DATABASE_PATH = INSTANCE_DIR / "tasks.db"


def get_db_connection():
    """Connect to the SQLite database."""
    INSTANCE_DIR.mkdir(exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """Create tables and seed demonstration accounts."""

    connection = get_db_connection()

    try:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK(role IN ('user', 'admin'))
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id)
                    REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT UNIQUE NOT NULL,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id)
                    REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # Demonstration accounts
        accounts = [
            ("user1", "User123!", "user"),
            ("user2", "User123!", "user"),
            ("admin", "Admin123!", "admin")
        ]

        for username, password, role in accounts:
            connection.execute(
                """
                INSERT OR IGNORE INTO users
                (username, password_hash, role)
                VALUES (?, ?, ?)
                """,
                (
                    username,
                    generate_password_hash(
                        password,
                        method="pbkdf2:sha256"
                    ),
                    role
                )
            )

        # Create demonstration tasks using usernames,
        # rather than assuming specific database IDs.
        demo_tasks = [
            (
                "user1",
                "Complete cybersecurity homework",
                "Finish the CS456 assignment."
            ),
            (
                "user2",
                "Study for final exam",
                "Review the course study materials."
            )
        ]

        for username, title, description in demo_tasks:
            connection.execute(
                """
                INSERT INTO tasks (user_id, title, description)
                SELECT users.id, ?, ?
                FROM users
                WHERE users.username = ?
                AND NOT EXISTS (
                    SELECT 1
                    FROM tasks
                    WHERE tasks.user_id = users.id
                    AND tasks.title = ?
                )
                """,
                (title, description, username, title)
            )

        connection.commit()

        print("Database initialized successfully!")
        print("Three demonstration accounts are ready.")

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
