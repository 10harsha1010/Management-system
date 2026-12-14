from flask import Flask, render_template, request, json
import psycopg2
import os
from dotenv import load_dotenv
from flask_cors import CORS
import re
from werkzeug.security import generate_password_hash, check_password_hash
import requests
import random
from datetime import datetime, timezone
import redis
import secrets

load_dotenv()
app = Flask(__name__)
CORS(app, origins=["http://localhost:5173"])

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/register", methods = ['POST'])
def register():
    username=request.form.get("username")
    password=request.form.get("password")
    email=request.form.get("email")

    if not username or not email or not password:
        return {"error":"All fields are required"}, 400
    
    res=validation(username, password, email)
    if not res:
        return {"error":"Invalid username, email or password"}, 400

    cursor=None
    conn=None

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT username FROM users WHERE username=%s",(username,))
        if cursor.fetchone():
            return {"error":"Username already exists"}, 409
    
        cursor.execute("SELECT email FROM users WHERE email=%s",(email,))
        if cursor.fetchone():
            return {"error":"Email already exists"}, 409
    
    except Exception as e:
        if conn:
            conn.rollback()
        print(e)
        return{"error":"Unexpected error"}, 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    otp=str(send_otp(email))
    r=get_cache()
    registration_id = secrets.token_urlsafe(32)
    password=generate_password_hash(password)
    otp=generate_password_hash(otp)

    r.set(
        f"pending:{registration_id}",
        json.dumps({
            "username": username,
            "email": email,
            "password": password,
            "otp": otp
        }),
        ex=300 
        )

    return {"message":"OTP sent to mail", "registration_id":registration_id}, 200

@app.route("/verifyotp", methods = ['POST'])
def verify_otp():
    otp_received=request.form.get("otp")
    registration_id=request.form.get("registration_id")

    if not otp_received:
        return {"error": "OTP is required"}, 400

    if not registration_id:
        return {"error": "Registration ID required"}, 400

    r=get_cache()
    data=r.get(f"pending:{registration_id}")

    if data is None:
        return {"error": "Registration expired or not found"}, 404

    registration_data = json.loads(data)
    username = registration_data["username"]
    email = registration_data["email"]
    password = registration_data["password"]
    otp = registration_data["otp"]

    if not check_password_hash(otp, otp_received):
        return {"error":"Wrong OTP, Try Again"},400

    conn=None
    cursor=None

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (username, password_hash, email) VALUES (%s,%s,%s)",(username, password, email))
        conn.commit()
        r.delete(f"pending:{registration_id}")
    
    except Exception as e:
        if conn:
            conn.rollback()
        print(e)
        return{"error":"Unexpected error"}, 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
    return {"message": "User registered successfully"}, 200
    
def validation(username, password, email):
    user_pattern = "^[A-Za-z][A-Za-z0-9_.]{2,15}$"
    pass_pattern = "^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[!@#$%^&_.])[A-Za-z0-9!@#$%^&_.]{8,}$"
    email_pattern = "^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$"

    if not re.fullmatch(user_pattern, username):
        return False

    if not re.fullmatch(pass_pattern, password):
        return False

    if not re.fullmatch(email_pattern, email):
        return False
    
    return True

def send_otp(email):
    otp=random.randint(100000,999999)

    response= requests.post(
        "https://api.resend.com/emails",
        headers={
            "Authorization": f"Bearer {os.getenv('RESEND_API_KEY')}",
            "Content-Type": "application/json"
        },
        json = {
            "from":os.getenv("RESEND_FROM_EMAIL"),
            "to": email,
            "subject":"PMS verification OTP",
            "text":f"""
Your OTP is {otp}

This otp is valid for the next 5 minutes.
Thank you.
"""
        },
        timeout=15
    )
    response.raise_for_status()
    return otp

def get_db_connection():
    conn = psycopg2.connect(
        host=os.getenv('DB_host'),
        port=os.getenv('DB_port'),
        database=os.getenv('DB_database'),
        user=os.getenv('DB_user'),
        password=os.getenv('DB_password')
    )
    return conn

def get_cache():
    r=redis.Redis.from_url(os.getenv("REDIS_URL"), decode_responses=True)
    return r

if __name__ == "__main__":
    app.run(debug=True)