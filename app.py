from dotenv import load_dotenv
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import os
import secrets
import hashlib

from datetime import datetime, timedelta, timezone

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    make_response,
    abort
)

from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash

from database import get_db_connection, initialize_database

load_dotenv()


# -----------------------------------------
# APPLICATION CONFIGURATION
# -----------------------------------------

app = Flask(__name__)
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[],
    storage_uri="memory://"
)
app.config['SECRET_KEY'] = os.environ['SECRET_KEY']


app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "local-development-only-change-before-deployment"
)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False  # Local HTTP only

csrf = CSRFProtect(app)
from flask_wtf.csrf import CSRFError

@app.errorhandler(CSRFError)
def handle_csrf_error(e):
    print("CSRF ERROR:", e.description)
    return e.description, 400

SESSION_COOKIE_NAME = "secure_session"
SESSION_DURATION_HOURS = 1


# -----------------------------------------
# SESSION MANAGEMENT
# -----------------------------------------

def create_session(user_id):
    """Generate a random session token and store its hash."""

    token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    expires_at = (
        datetime.now(timezone.utc)
        + timedelta(hours=SESSION_DURATION_HOURS)
    ).isoformat()

    connection = get_db_connection()

    try:
        connection.execute(
            """
            INSERT INTO sessions (user_id, token_hash, expires_at)
            VALUES (?, ?, ?)
            """,
            (user_id, token_hash, expires_at)
        )

        connection.commit()

    finally:
        connection.close()

    return token


def get_current_user():
    """Validate the session token against server-side storage."""

    token = request.cookies.get(SESSION_COOKIE_NAME)

    if not token:
        return None

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    connection = get_db_connection()

    try:
        session = connection.execute(
            """
            SELECT
                sessions.user_id,
                sessions.expires_at,
                users.username,
                users.role
            FROM sessions
            JOIN users
                ON sessions.user_id = users.id
            WHERE sessions.token_hash = ?
            """,
            (token_hash,)
        ).fetchone()

        if session is None:
            return None

        expiration = datetime.fromisoformat(
            session["expires_at"]
        )

        if expiration <= datetime.now(timezone.utc):

            connection.execute(
                "DELETE FROM sessions WHERE token_hash = ?",
                (token_hash,)
            )

            connection.commit()

            return None

        return {
            "id": session["user_id"],
            "username": session["username"],
            "role": session["role"]
        }

    finally:
        connection.close()


# -----------------------------------------
# HOME PAGE
# -----------------------------------------

@app.route("/")
def home():

    user = get_current_user()

    if user:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# -----------------------------------------
# LOGIN
# -----------------------------------------

@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute", methods=["POST"])
def login():

    error = None

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        connection = get_db_connection()

        try:
            user = connection.execute(
                """
                SELECT *
                FROM users
                WHERE username = ?
                """,
                (username,)
            ).fetchone()

        finally:
            connection.close()

        if user and check_password_hash(
            user["password_hash"],
            password
        ):

            # Create a fresh session after authentication.
            token = create_session(user["id"])

            response = make_response(
                redirect(url_for("dashboard"))
            )

            response.set_cookie(
                SESSION_COOKIE_NAME,
                token,
                httponly=True,
                secure=app.config['SESSION_COOKIE_SECURE'],
                samesite="Lax",
                max_age=SESSION_DURATION_HOURS * 3600,
                path="/"
            )

            return response

        error = "Invalid username or password."

    return render_template(
        "login.html",
        error=error
    )


# -----------------------------------------
# STANDARD USER DASHBOARD
# -----------------------------------------

@app.route("/dashboard")
def dashboard():

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        tasks = connection.execute(
            """
            SELECT *
            FROM tasks
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user["id"],)
        ).fetchall()

    finally:
        connection.close()

    return render_template(
        "dashboard.html",
        user=user,
        tasks=tasks
    )


# -----------------------------------------
# CREATE TASK
# -----------------------------------------

@app.route("/tasks/create", methods=["POST"])
def create_task():

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    title = request.form.get(
        "title", ""
    ).strip()

    description = request.form.get(
        "description", ""
    ).strip()

    if not title or len(title) > 120:
        abort(400)

    if len(description) > 500:
        abort(400)

    connection = get_db_connection()

    try:
        connection.execute(
            """
            INSERT INTO tasks
            (user_id, title, description)
            VALUES (?, ?, ?)
            """,
            (user["id"], title, description)
        )

        connection.commit()

    finally:
        connection.close()

    return redirect(url_for("dashboard"))


# -----------------------------------------
# COMPLETE OWN TASK
# -----------------------------------------

@app.route(
    "/tasks/<int:task_id>/complete",
    methods=["POST"]
)
def complete_task(task_id):

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        cursor = connection.execute(
            """
            UPDATE tasks
            SET completed = 1
            WHERE id = ?
            AND user_id = ?
            """,
            (task_id, user["id"])
        )

        connection.commit()

        if cursor.rowcount == 0:
            abort(404)

    finally:
        connection.close()

    return redirect(url_for("dashboard"))


# -----------------------------------------
# DELETE OWN TASK
# -----------------------------------------

@app.route(
    "/tasks/<int:task_id>/delete",
    methods=["POST"]
)
def delete_task(task_id):

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        cursor = connection.execute(
            """
            DELETE FROM tasks
            WHERE id = ?
            AND user_id = ?
            """,
            (task_id, user["id"])
        )

        connection.commit()

        if cursor.rowcount == 0:
            abort(404)

    finally:
        connection.close()

    return redirect(url_for("dashboard"))


# -----------------------------------------
# ADMINISTRATOR DASHBOARD
# -----------------------------------------

@app.route("/admin")
def admin_dashboard():

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    # Only administrators can access this route.
    if user["role"] != "admin":
        abort(403)

    connection = get_db_connection()

    try:
        tasks = connection.execute(
            """
            SELECT
                tasks.*,
                users.username
            FROM tasks
            JOIN users
                ON tasks.user_id = users.id
            ORDER BY tasks.id DESC
            """
        ).fetchall()

    finally:
        connection.close()

    return render_template(
        "admin.html",
        user=user,
        tasks=tasks
    )


# -----------------------------------------
# ADMINISTRATOR DELETE TASK
# -----------------------------------------

@app.route(
    "/admin/tasks/<int:task_id>/delete",
    methods=["POST"]
)
def admin_delete_task(task_id):

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    if user["role"] != "admin":
        abort(403)

    connection = get_db_connection()

    try:
        cursor = connection.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )

        connection.commit()

        if cursor.rowcount == 0:
            abort(404)

    finally:
        connection.close()

    return redirect(url_for("admin_dashboard"))


# -----------------------------------------
# LOGOUT
# -----------------------------------------

@app.route("/logout", methods=["POST"])
def logout():

    token = request.cookies.get(SESSION_COOKIE_NAME)

    if token:

        token_hash = hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

        connection = get_db_connection()

        try:
            connection.execute(
                """
                DELETE FROM sessions
                WHERE token_hash = ?
                """,
                (token_hash,)
            )

            connection.commit()

        finally:
            connection.close()

    response = make_response(
        redirect(url_for("login"))
    )

    response.delete_cookie(
        SESSION_COOKIE_NAME,
        path="/"
    )

    return response


# -----------------------------------------
# START APPLICATION
# -----------------------------------------

if __name__ == "__main__":

    initialize_database()

    app.run(host="127.0.0.1", port=5000, debug=False)
