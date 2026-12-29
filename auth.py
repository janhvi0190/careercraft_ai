import re
import sqlite3
import bcrypt

DB_PATH = "users.db"

def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash BLOB NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

def is_valid_email(email: str) -> bool:
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w{2,}$"
    return bool(re.match(pattern, email.strip()))

def check_password_strength(password: str) -> tuple[bool, str]:
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must include at least 1 uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must include at least 1 lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must include at least 1 number."
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=/\\]", password):
        return False, "Password must include at least 1 special character (!@#$...). "
    return True, "Strong password."

def register_user(email: str, password: str) -> tuple[bool, str]:
    init_db()
    clean_email = email.strip().lower()

    if not is_valid_email(clean_email):
        return False, "Please enter a valid email address."

    is_strong, msg = check_password_strength(password)
    if not is_strong:
        return False, msg

    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                (clean_email, hashed),
            )
        return True, "Account created successfully! Please log in."
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."

def authenticate_user(email: str, password: str) -> tuple[bool, str]:
    init_db()
    clean_email = email.strip().lower()

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "SELECT password_hash FROM users WHERE email = ?", (clean_email,)
        )
        row = cursor.fetchone()

    if not row:
        return False, "No account found with this email."

    stored_hash = row[0]
    if bcrypt.checkpw(password.encode("utf-8"), stored_hash):
        return True, "Login successful!"
    return False, "Incorrect password. Please try again."
