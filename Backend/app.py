
from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
from mysql.connector import IntegrityError
import os
import re
import logging

app = Flask(__name__)

# ===============================
# Application Configuration
# ===============================

logging.basicConfig(level=logging.INFO)

# CORS Configuration
# Credentials are not required by the current frontend fetch request.
CORS(
    app,
    resources={r"/*": {"origins": "*"}},
    supports_credentials=False
)


# ===============================
# Database Connection Function
# ===============================

def get_db_connection():

    return mysql.connector.connect(
        host=os.environ.get(
            "DB_HOST",
            "gateway01.ap-southeast-1.prod.aws.tidbcloud.com"
        ),
        user=os.environ.get(
            "DB_USER",
            "VhVBHqfkiAdJRDU.root"
        ),
        password=os.environ.get("DB_PASSWORD", "trcsQfVz4Vkmb7hV"),
        database=os.environ.get("DB_NAME", "registration_db"),
        port=int(os.environ.get("DB_PORT", 4000)),
        ssl_disabled=False,
        connection_timeout=10,
        autocommit=True
    )


# ===============================
# Input Validation
# ===============================

def validate_registration(name, email, phone):

    if not name or not email or not phone:
        return "Please fill all fields."

    if len(name) > 100:
        return "Name must not exceed 100 characters."

    if not re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email):
        return "Please enter a valid email address."

    if not re.fullmatch(r"[0-9]{10}", phone):
        return "Please enter a valid 10-digit phone number."

    return None


# ===============================
# Register API
# ===============================

@app.route("/register", methods=["POST"])
def register():

    db = None
    cursor = None

    try:

        # Check JSON request
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "success": False,
                "message": "Invalid request data."
            }), 400

        # Get form data
        name = data.get("name")
        email = data.get("email")
        phone = data.get("phone")

        # Ensure values are strings
        if not all(isinstance(value, str) for value in (name, email, phone)):
            return jsonify({
                "success": False,
                "message": "Please enter valid registration details."
            }), 400

        # Remove unnecessary spaces
        name = name.strip()
        email = email.strip().lower()
        phone = phone.strip()

        # Validate input
        error = validate_registration(name, email, phone)

        if error:
            return jsonify({
                "success": False,
                "message": error
            }), 400

        # Connect to database
        db = get_db_connection()
        cursor = db.cursor()

        # Check duplicate email
        cursor.execute(
            "SELECT 1 FROM users WHERE email = %s LIMIT 1",
            (email,)
        )

        if cursor.fetchone():
            return jsonify({
                "success": False,
                "message": "Email already exists."
            }), 409

        # Check duplicate phone
        cursor.execute(
            "SELECT 1 FROM users WHERE phone = %s LIMIT 1",
            (phone,)
        )

        if cursor.fetchone():
            return jsonify({
                "success": False,
                "message": "Phone number already exists."
            }), 409

        # Insert registration data
        cursor.execute(
            """
            INSERT INTO users (name, email, phone)
            VALUES (%s, %s, %s)
            """,
            (name, email, phone)
        )

        logging.info("New registration completed successfully.")

        return jsonify({
            "success": True,
            "message": "Registration Successful"
        }), 201

    except IntegrityError:

        # Handles duplicate entries if database unique constraints exist
        return jsonify({
            "success": False,
            "message": "Email or phone number already exists."
        }), 409

    except Exception:

        logging.exception("Registration API error")

        return jsonify({
            "success": False,
            "message": "Unable to complete registration. Please try again later."
        }), 500

    finally:

        if cursor:
            cursor.close()

        if db and db.is_connected():
            db.close()


# ===============================
# Home Route
# ===============================

@app.route("/")
def home():

    return jsonify({
        "success": True,
        "message": "Backend Running Successfully"
    })


# ===============================
# Health Check Route
# ===============================

@app.route("/health")
def health():

    return jsonify({
        "success": True,
        "message": "API is running."
    })


# ===============================
# Run Server
# ===============================

if __name__ == "__main__":

    port = int(os.environ.get("PORT", 5000))

    app.run(
        host="0.0.0.0",
        port=port
    )
