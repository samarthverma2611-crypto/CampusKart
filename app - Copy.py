
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
import sqlite3
from werkzeug.security import (
    generate_password_hash, check_password_hash
)

app = Flask(__name__)
app.secret_key = "campuskart_secret_key_123"


# DATABASE CONNECTION
def get_db_connection():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


# HOMEPAGE
@app.route("/")
@app.route("/home")
def home():
    return render_template("index.html")


# STUDENT REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not name or not email or not phone or not password:
            return "Please fill in all registration fields."

        hashed_password = generate_password_hash(password)

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO users (name, email, password, phone)
                VALUES (?, ?, ?, ?)
            """, (name, email, hashed_password, phone))

            conn.commit()
            conn.close()

            flash("Registration successful! Please login.")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            conn.close()
            return "This email is already registered!"

    return render_template("registration.html")


# STUDENT LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        )

        user = cursor.fetchone()

        if user:
            stored_password = user["password"]

            # Verify hashed password
            try:
                password_valid = check_password_hash(
                    stored_password, password
                )
            except (ValueError, TypeError):
                password_valid = False

            # Support old plain-text accounts during migration
            if not password_valid and stored_password == password:
                password_valid = True

                # Upgrade old password to a secure hash
                cursor.execute("""
                    UPDATE users
                    SET password = ?
                    WHERE id = ?
                """, (
                    generate_password_hash(password),
                    user["id"]
                ))

            if password_valid:

                # Store student information in session
                session["user_id"] = user["id"]
                session["user_name"] = user["name"]
                session["user_email"] = user["email"]

                # Record successful login
                cursor.execute("""
                    INSERT INTO login_history (user_id)
                    VALUES (?)
                """, (user["id"],))

                conn.commit()
                conn.close()

                return redirect(url_for("home"))

        conn.close()
        return "Invalid email or password!"

    return render_template("login.html")


# STUDENT LOGOUT
@app.route("/logout")
def logout():

    session.clear()
    flash("You have been logged out.")

    return redirect(url_for("login"))


# RUN APPLICATION
if __name__ == "__main__":
    app.run(debug=True)

