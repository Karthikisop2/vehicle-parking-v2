import csv
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import io
import smtplib
from celery.schedules import crontab
from datetime import datetime, timedelta
import json
import logging
import os
from flask import Flask, jsonify, request, make_response
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity, get_jwt
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import random
import string
from dotenv import load_dotenv
from celery import Celery
import redis
import uuid
from functools import lru_cache
import redis
# Load environment variables
load_dotenv()

# Configure Flask
app = Flask(__name__)
CORS(app, resources={r"/api/*": {
    "origins": "http://localhost:5173",
    "allow_headers": ["Content-Type", "Authorization"],
    "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    "supports_credentials": True
}})
app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'your-secret-key')
app.config['broker_url'] = 'redis://localhost:6379/0'
app.config['result_backend'] = 'redis://localhost:6379/0'
jwt = JWTManager(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configure Celery
celery = Celery('app', broker=app.config['broker_url'], backend=app.config['result_backend'])
celery.conf.update(app.config)
celery.conf.timezone = 'Asia/Kolkata'

redis_client = redis.Redis(host='localhost', port=6379, db=0)

# Database connection
def get_db():
    conn = sqlite3.connect('parking.db', check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

# Initialize database
def init_db():
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'user'))
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS parking_lots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prime_location_name TEXT NOT NULL,
            price_per_hour REAL NOT NULL CHECK(price_per_hour > 0),
            address TEXT NOT NULL,
            pin_code TEXT NOT NULL CHECK(pin_code GLOB '[0-9][0-9][0-9][0-9][0-9][0-9]'),
            maximum_number_of_spots INTEGER NOT NULL CHECK(maximum_number_of_spots > 0)
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS parking_spots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lot_id INTEGER NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('A', 'O')),
            user_id INTEGER,
            FOREIGN KEY(lot_id) REFERENCES parking_lots(id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            spot_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            parking_timestamp TEXT NOT NULL,
            leaving_timestamp TEXT,
            parking_cost REAL NOT NULL CHECK(parking_cost >= 0),
            total_price REAL CHECK(total_price >= 0),
            paid INTEGER NOT NULL DEFAULT 0 CHECK(paid IN (0, 1)),
            FOREIGN KEY(spot_id) REFERENCES parking_spots(id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )''')
        c.execute('SELECT COUNT(*) FROM users WHERE role = "admin"')
        if c.fetchone()[0] == 0:
            c.execute('INSERT INTO users (username, password, email, full_name, role) VALUES (?, ?, ?, ?, ?)',
                      ('admin', generate_password_hash('admin123'), 'karthikisop2@gmail.com', 'Admin User', 'admin'))
        conn.commit()

def migrate_db():
    with get_db() as conn:
        c = conn.cursor()
        try:
            c.execute("ALTER TABLE parking_lots RENAME COLUMN price TO price_per_hour")
        except sqlite3.OperationalError:
            pass  # Column already renamed
        try:
            c.execute("ALTER TABLE reservations ADD COLUMN total_price REAL CHECK(total_price >= 0)")
        except sqlite3.OperationalError:
            pass  # Column already exists
        # Ensure parking_cost is removed or repurposed if not needed
        try:
            c.execute("ALTER TABLE reservations DROP COLUMN parking_cost")
        except sqlite3.OperationalError:
            pass  # Column already dropped
        conn.commit()

# Celery tasks
@celery.task
def send_daily_reminder(email, message):
    from_email = 'karthikisop2@gmail.com'
    smtp_user = os.environ.get('SMTP_USER', 'karthikisop2@gmail.com')
    try:
        logger.info(f"Preparing to send daily reminder email from {from_email} to {email} using SMTP user {smtp_user}")
        with get_db() as conn:
            c = conn.cursor()
            c.execute('SELECT id FROM users WHERE email = ?', (email,))
            user = c.fetchone()
            if not user:
                logger.error(f"No user found for email {email}")
                raise ValueError(f"No user found for email {email}")
            user_id = user['id']
            c.execute('''
                SELECT r.*, s.lot_id, l.prime_location_name, l.price_per_hour 
                FROM reservations r 
                JOIN parking_spots s ON r.spot_id = s.id 
                JOIN parking_lots l ON s.lot_id = l.id 
                WHERE r.user_id = ? AND r.leaving_timestamp IS NULL
            ''', (user_id,))
            active_reservations = [dict(row) for row in c.fetchall()]
            active_table = ""
            if active_reservations:
                active_table = """
                    <h3>Your Active Reservations</h3>
                    <table border="1">
                        <tr>
                            <th>ID</th>
                            <th>Lot Name</th>
                            <th>Spot ID</th>
                            <th>Parking Time</th>
                            <th>Estimated Cost</th>
                            <th>Status</th>
                        </tr>
                """
                for r in active_reservations:
                    parking_time = datetime.fromisoformat(r['parking_timestamp'])
                    hours = (datetime.now() - parking_time).total_seconds() / 3600
                    estimated_cost = r['price_per_hour'] * max(1, round(hours))
                    active_table += f"""
                        <tr>
                            <td>{r['id']}</td>
                            <td>{r['prime_location_name']}</td>
                            <td>{r['spot_id']}</td>
                            <td>{datetime.fromisoformat(r['parking_timestamp']).strftime('%d-%b-%Y %I:%M %p')}</td>
                            <td>₹{estimated_cost:.2f}</td>
                            <td>{'Paid' if r['paid'] else 'Unpaid'}</td>
                        </tr>
                    """
                active_table += "</table>"
            else:
                active_table = "<h3>Your Active Reservations</h3><p>No active reservations.</p>"

            msg = MIMEMultipart()
            msg['From'] = from_email
            msg['To'] = email
            msg['Subject'] = 'Daily Parking Reminder'
            html = f"""
            <html>
            <body>
                <h2>Daily Parking Reminder</h2>
                <p>{message}</p>
                {active_table}
            </body>
            </html>
            """
            msg.attach(MIMEText(html, 'html'))
            with smtplib.SMTP('smtp.gmail.com', 587) as server:
                server.starttls()
                server.login(smtp_user, os.environ.get('SMTP_PASS', 'cdbi gjfu akev lywm'))
                server.send_message(msg)
        logger.info(f"Successfully sent daily reminder email from {from_email} to {email}")
    except Exception as e:
        logger.error(f"Failed to send daily reminder email from {from_email} to {email}: {str(e)}")
        raise

@celery.task
def send_monthly_report(email, report_data):
    from_email = 'karthikisop2@gmail.com'
    smtp_user = os.environ.get('SMTP_USER', 'karthikisop2@gmail.com')
    try:
        logger.info(f"Preparing to send monthly report email from {from_email} to {email} using SMTP user {smtp_user}")
        with get_db() as conn:
            c = conn.cursor()
            c.execute('''
                SELECT r.*, s.lot_id, l.prime_location_name, l.price_per_hour 
                FROM reservations r 
                JOIN parking_spots s ON r.spot_id = s.id 
                JOIN parking_lots l ON s.lot_id = l.id 
                WHERE r.user_id = ? AND r.leaving_timestamp IS NULL
            ''', (report_data['user_id'],))
            active_reservations = [dict(row) for row in c.fetchall()]
            active_table = ""
            if active_reservations:
                active_table = """
                    <h3>Your Active Reservations</h3>
                    <table border="1">
                        <tr>
                            <th>ID</th>
                            <th>Lot Name</th>
                            <th>Spot ID</th>
                            <th>Parking Time</th>
                            <th>Estimated Cost</th>
                            <th>Status</th>
                        </tr>
                """
                for r in active_reservations:
                    parking_time = datetime.fromisoformat(r['parking_timestamp'])
                    hours = (datetime.now() - parking_time).total_seconds() / 3600
                    estimated_cost = r['price_per_hour'] * max(1, round(hours))
                    active_table += f"""
                        <tr>
                            <td>{r['id']}</td>
                            <td>{r['prime_location_name']}</td>
                            <td>{r['spot_id']}</td>
                            <td>{datetime.fromisoformat(r['parking_timestamp']).strftime('%d-%b-%Y %I:%M %p')}</td>
                            <td>₹{estimated_cost:.2f}</td>
                            <td>{'Paid' if r['paid'] else 'Unpaid'}</td>
                        </tr>
                    """
                active_table += "</table>"
            else:
                active_table = "<h3>Your Active Reservations</h3><p>No active reservations.</p>"
            
            past_table = ""
            if report_data['reservations']:
                past_table = """
                    <h3>Past Reservations</h3>
                    <table border="1">
                        <tr>
                            <th>ID</th>
                            <th>Lot Name</th>
                            <th>Parking Time</th>
                            <th>Leaving Time</th>
                            <th>Cost</th>
                            <th>Status</th>
                        </tr>
                """
                for r in report_data['reservations']:
                    past_table += f"""
                        <tr>
                            <td>{r['id']}</td>
                            <td>{r['prime_location_name']}</td>
                            <td>{datetime.fromisoformat(r['parking_timestamp']).strftime('%d-%b-%Y %I:%M %p')}</td>
                            <td>{datetime.fromisoformat(r['leaving_timestamp']).strftime('%d-%b-%Y %I:%M %p') if r['leaving_timestamp'] else 'N/A'}</td>
                            <td>₹{r['total_price']:.2f}</td>
                            <td>{'Paid' if r['paid'] else 'Unpaid'}</td>
                        </tr>
                    """
                past_table += "</table>"
            else:
                past_table = "<h3>Past Reservations</h3><p>No past reservations available.</p>"

            msg = MIMEMultipart()
            msg['From'] = from_email
            msg['To'] = email
            msg['Subject'] = 'Monthly Parking Report'
            html = f"""
            <html>
            <body>
                <h2>Monthly Parking Report</h2>
                <p>Most Used Lot: {report_data['most_used_lot']}</p>
                <p>Total Cost: ₹{report_data['total_cost']:.2f}</p>
                {active_table}
                {past_table}
            </body>
            </html>
            """
            msg.attach(MIMEText(html, 'html'))
            with smtplib.SMTP('smtp.gmail.com', 587) as server:
                server.starttls()
                server.login(smtp_user, os.environ.get('SMTP_PASS', 'cdbi gjfu akev lywm'))
                server.send_message(msg)
        logger.info(f"Successfully sent monthly report email from {from_email} to {email}")
    except Exception as e:
        logger.error(f"Failed to send monthly report email from {from_email} to {email}: {str(e)}")
        raise

@celery.task
def send_confirmation_email(email, full_name, report_data):
    from_email = 'karthikisop2@gmail.com'
    smtp_user = os.environ.get('SMTP_USER', 'karthikisop2@gmail.com')
    try:
        logger.info(f"Preparing to send confirmation email from {from_email} to {email} for user {full_name} using SMTP user {smtp_user}")
        msg = MIMEMultipart()
        msg['From'] = from_email
        msg['To'] = email
        msg['Subject'] = 'Daily Parking Reminders Subscription Confirmation'
        html = f"""
        <html>
        <body>
            <h2>Daily Parking Reminders Subscription</h2>
            <p>Dear {full_name},</p>
            <p>You have successfully subscribed to daily parking reminders. Below is your current parking report for the last 30 days:</p>
            <h3>Parking Report</h3>
            <p>Most Used Lot: {report_data['most_used_lot']}</p>
            <p>Total Cost: ₹{report_data['total_cost']:.2f}</p>
            <h4>Reservations</h4>
            <table border="1">
                <tr>
                    <th>ID</th><th>Lot Name</th><th>Parking Time</th><th>Leaving Time</th><th>Cost</th>
                </tr>
                {"".join(f"<tr><td>{r['id']}</td><td>{r['prime_location_name']}</td><td>{datetime.fromisoformat(r['parking_timestamp']).strftime('%d-%b-%Y %I:%M %p')}</td><td>{datetime.fromisoformat(r['leaving_timestamp']).strftime('%d-%b-%Y %I:%M %p') if r['leaving_timestamp'] else 'N/A'}</td><td>₹{r['total_price']:.2f}</td></tr>" for r in report_data['reservations'])}
            </table>
        </body>
        </html>
        """
        msg.attach(MIMEText(html, 'html'))
        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()
            server.login(smtp_user, os.environ.get('SMTP_PASS', 'cdbi gjfu akev lywm'))
            server.send_message(msg)
        logger.info(f"Successfully sent confirmation email from {from_email} to {email} for user {full_name}")
    except Exception as e:
        logger.error(f"Failed to send confirmation email from {from_email} to {email} for user {full_name}: {str(e)}")
        raise

@celery.task
def export_csv_async(user_id, email):
    from_email = 'karthikisop2@gmail.com'
    smtp_user = os.environ.get('SMTP_USER', 'karthikisop2@gmail.com')
    smtp_pass = os.environ.get('SMTP_PASS', 'cdbi gjfu akev lywm')
    try:
        logger.info(f"Preparing to send CSV export email from {from_email} to {email} for user_id {user_id} using SMTP user {smtp_user}")
        with get_db() as conn:
            c = conn.cursor()
            c.execute('''
                SELECT r.id, r.parking_timestamp, r.leaving_timestamp, r.total_price, 
                       r.spot_id, s.lot_id, l.prime_location_name, l.price_per_hour, r.paid
                FROM reservations r 
                JOIN parking_spots s ON r.spot_id = s.id 
                JOIN parking_lots l ON s.lot_id = l.id 
                WHERE r.user_id = ?
            ''', (user_id,))
            reservations = [dict(row) for row in c.fetchall()]
            for r in reservations:
                if r['leaving_timestamp'] is None:
                    parking_time = datetime.fromisoformat(r['parking_timestamp'])
                    hours = (datetime.now() - parking_time).total_seconds() / 3600
                    r['estimated_total_price'] = r['price_per_hour'] * max(1, round(hours))
                else:
                    r['estimated_total_price'] = r['total_price'] or 0
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['Reservation ID', 'Location Name', 'Spot ID', 'Lot ID', 
                            'Parking Timestamp', 'Leaving Timestamp', 
                            'Estimated Price', 'Total Price', 'Paid Status'])
            for r in reservations:
                writer.writerow([
                    r['id'],
                    r['prime_location_name'],
                    r['spot_id'],
                    r['lot_id'],
                    r['parking_timestamp'],
                    r['leaving_timestamp'] or 'N/A',
                    f"₹{r['estimated_total_price']:.2f}",
                    f"₹{r['total_price']:.2f}" if r['total_price'] is not None else '₹0.00',
                    'Paid' if r['paid'] else 'Unpaid'
                ])
            csv_data = output.getvalue()
            msg = MIMEMultipart()
            msg['From'] = from_email
            msg['To'] = email
            msg['Subject'] = 'Your Parking History CSV'
            msg.attach(MIMEText('Please find your parking history attached.', 'plain'))
            part = MIMEApplication(csv_data.encode('utf-8'), Name='parking_history.csv')
            part['Content-Disposition'] = 'attachment; filename="parking_history.csv"'
            msg.attach(part)
            with smtplib.SMTP(os.environ.get('SMTP_SERVER', 'smtp.gmail.com'), 
                            os.environ.get('SMTP_PORT', 587)) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        logger.info(f"Successfully sent CSV export email from {from_email} to {email} for user_id {user_id}")
    except Exception as e:
        logger.error(f"Failed to send CSV export email from {from_email} to {email} for user_id {user_id}: {str(e)}")
        raise
    
@celery.task
def schedule_monthly_reports():
    from_email = 'karthikisop2@gmail.com'
    logger.info("Starting monthly reports task")
    with get_db() as conn:
        c = conn.cursor()
        c.execute("SELECT email, id, full_name FROM users WHERE role = 'user'")
        users = [dict(row) for row in c.fetchall()]
        logger.info(f"Found {len(users)} users with role 'user' for monthly reports")
        for user in users:
            c.execute('''
                SELECT r.*, s.lot_id, l.prime_location_name, l.price_per_hour 
                FROM reservations r 
                JOIN parking_spots s ON r.spot_id = s.id 
                JOIN parking_lots l ON s.lot_id = l.id 
                WHERE r.user_id = ? AND r.leaving_timestamp IS NOT NULL AND r.parking_timestamp >= ?
            ''', (user['id'], (datetime.now() - timedelta(days=30)).isoformat()))
            reservations = [dict(row) for row in c.fetchall()]
            lot_counts = {}
            for r in reservations:
                lot_counts[r['prime_location_name']] = lot_counts.get(r['prime_location_name'], 0) + 1
            most_used_lot = max(lot_counts, key=lot_counts.get, default='None') if lot_counts else 'None'
            report_data = {
                'reservations': reservations,
                'most_used_lot': most_used_lot,
                'total_cost': float(sum(r['total_price'] for r in reservations if r['total_price'] is not None)),
                'user_id': user['id']
            }
            logger.info(f"Queuing monthly report email from {from_email} to {user['email']} for user {user['full_name']} with {len(reservations)} reservations")
            send_monthly_report.delay(user['email'], report_data)
        logger.info(f"Completed queuing monthly reports for {len(users)} users")

@celery.task
def schedule_daily_reminders():
    from_email = 'karthikisop2@gmail.com'
    logger.info("Starting daily reminders task")
    with get_db() as conn:
        c = conn.cursor()
        c.execute("SELECT email, full_name FROM users WHERE role = 'user'")
        users = [dict(row) for row in c.fetchall()]
        logger.info(f"Found {len(users)} users with role 'user' for daily reminders")
        for user in users:
            message = f"Dear {user['full_name']}, you have subscribed to daily parking reminders. Please book a parking spot if needed."
            logger.info(f"Queuing daily reminder email from {from_email} to {user['email']} for user {user['full_name']}")
            send_daily_reminder.delay(user['email'], message)
        logger.info(f"Completed queuing daily reminders for {len(users)} users")

# Celery configuration
celery.conf.update(
    broker_url='redis://localhost:6379/0',
    result_backend='redis://localhost:6379/0',
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Kolkata',
    enable_utc=True,
    beat_schedule={
        'send-daily-reminders': {
            'task': 'app.schedule_daily_reminders',
            'schedule': crontab(hour=19, minute=20),
        },
        'send-monthly-reports': {
            'task': 'app.schedule_monthly_reports',
            'schedule': crontab(day_of_month=19, hour=15, minute=11),
        },
    }
)

@app.route('/api/captcha', methods=['GET'])
def captcha():
    a, b = random.randint(1, 10), random.randint(1, 10)
    question = f"What is {a} + {b}?"
    answer = str(a + b)
    # Generate a unique CAPTCHA ID
    captcha_id = str(uuid.uuid4())
    # Store the answer in Redis with a 5-minute expiration
    redis_client.setex(f"captcha:{captcha_id}", 300, answer)
    return jsonify({'question': question, 'captcha_id': captcha_id})

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    required_fields = ['username', 'password', 'email', 'full_name', 'captcha', 'captcha_id']
    if not all(k in data for k in required_fields):
        return jsonify({'error': 'Missing required fields'}), 400
    
    # Validate CAPTCHA
    captcha_answer = redis_client.get(f"captcha:{data['captcha_id']}")
    if not captcha_answer:
        return jsonify({'error': 'CAPTCHA expired or invalid'}), 400
    if data['captcha'].strip() != captcha_answer.decode('utf-8'):
        return jsonify({'error': 'Incorrect CAPTCHA answer'}), 400
    
    # Delete CAPTCHA from Redis after validation
    redis_client.delete(f"captcha:{data['captcha_id']}")
    
    # Check cache for existing user
    cache_key = f"user:{data['username']}:{data['email']}"
    cached_user = redis_client.get(cache_key)
    if cached_user:
        return jsonify({'error': 'Username or email already exists (cached)'}), 400
    
    # Existing validation for other fields
    if len(data['username']) < 3 or len(data['username']) > 20 or not data['username'].isalnum():
        return jsonify({'error': 'Username must be 3-20 alphanumeric characters'}), 400
    if len(data['password']) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400
    if not data['email'] or '@' not in data['email']:
        return jsonify({'error': 'Invalid email address'}), 400
    
    with get_db() as conn:
        c = conn.cursor()
        try:
            c.execute('INSERT INTO users (username, password, email, full_name, role) VALUES (?, ?, ?, ?, ?)',
                      (data['username'], generate_password_hash(data['password']), data['email'], data['full_name'], 'user'))
            conn.commit()
            # Cache successful registration for 10 minutes
            redis_client.setex(cache_key, 600, 'registered')
            return jsonify({'message': 'User registered successfully'})
        except sqlite3.IntegrityError:
            # Cache the failed attempt for 1 minute
            redis_client.setex(cache_key, 60, 'registered')
            return jsonify({'error': 'Username or email already exists'}), 400
             
@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    if not all(k in data for k in ['username', 'password']):
        return jsonify({'error': 'Missing required fields'}), 400
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT * FROM users WHERE username = ?', (data['username'],))
        user = c.fetchone()
        if user and check_password_hash(user['password'], data['password']):
            access_token = create_access_token(identity=str(user['id']), additional_claims={'role': user['role']})
            return jsonify({'token': access_token, 'role': user['role'], 'username': user['username']})
        return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/users', methods=['GET'])
@jwt_required()
def get_users():
    claims = get_jwt()
    if claims.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT id, username, email, full_name, role FROM users WHERE role = "user"')
        users = [dict(row) for row in c.fetchall()]
        return jsonify(users)

@app.route('/api/parking_lots', methods=['GET'])
@jwt_required()
def get_parking_lots():
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT * FROM parking_lots')
        lots = [dict(row) for row in c.fetchall()]
        return jsonify(lots)

@app.route('/api/parking_lots', methods=['POST'])
@jwt_required()
def create_parking_lot():
    claims = get_jwt()
    if claims.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    data = request.get_json()
    required_fields = ['name', 'price_per_hour', 'address', 'pin_code', 'max_spots']
    if not all(k in data for k in required_fields):
        return jsonify({'error': 'Missing required fields'}), 400
    with get_db() as conn:
        c = conn.cursor()
        try:
            c.execute('INSERT INTO parking_lots (prime_location_name, price_per_hour, address, pin_code, maximum_number_of_spots) VALUES (?, ?, ?, ?, ?)',
                      (data['name'].strip(), data['price_per_hour'], data['address'].strip(), data['pin_code'], data['max_spots']))
            lot_id = c.lastrowid
            for _ in range(data['max_spots']):
                c.execute('INSERT INTO parking_spots (lot_id, status) VALUES (?, ?)', (lot_id, 'A'))
            conn.commit()
            return jsonify({'message': 'Parking lot created', 'lot_id': lot_id})
        except sqlite3.IntegrityError as e:
            logger.error(f"IntegrityError in create_parking_lot: {str(e)}")
            return jsonify({'error': 'Invalid data or duplicate entry'}), 400
        

@app.route('/api/parking_lots/<int:lot_id>', methods=['PUT'])
@jwt_required()
def update_parking_lot(lot_id):
    claims = get_jwt()
    if claims.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    data = request.get_json()
    required_fields = ['prime_location_name', 'price_per_hour', 'address', 'pin_code', 'maximum_number_of_spots']
    if not all(k in data for k in required_fields):
        return jsonify({'error': 'Missing required fields'}), 400
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT maximum_number_of_spots FROM parking_lots WHERE id = ?', (lot_id,))
        result = c.fetchone()
        if not result:
            return jsonify({'error': 'Parking lot not found'}), 404
        current_spots = result['maximum_number_of_spots']
        new_spots = data['maximum_number_of_spots']
        c.execute('SELECT COUNT(*) as count FROM parking_spots WHERE lot_id = ? AND status = "O"', (lot_id,))
        occupied = c.fetchone()['count']
        if new_spots < occupied:
            return jsonify({'error': 'Cannot reduce spots below occupied count'}), 400
        c.execute('UPDATE parking_lots SET prime_location_name = ?, price_per_hour = ?, address = ?, pin_code = ?, maximum_number_of_spots = ? WHERE id = ?',
                  (data['prime_location_name'].strip(), data['price_per_hour'], data['address'].strip(), data['pin_code'], new_spots, lot_id))
        if new_spots > current_spots:
            for _ in range(new_spots - current_spots):
                c.execute('INSERT INTO parking_spots (lot_id, status) VALUES (?, ?)', (lot_id, 'A'))
        elif new_spots < current_spots:
            c.execute('SELECT id FROM parking_spots WHERE lot_id = ? AND status = "A"', (lot_id,))
            available_spots = c.fetchall()
            spots_to_delete = len(available_spots) - (new_spots - occupied)
            if spots_to_delete > 0:
                spot_ids = [spot['id'] for spot in available_spots[:spots_to_delete]]
                c.execute('DELETE FROM parking_spots WHERE id IN ({})'.format(','.join('?' * len(spot_ids))), spot_ids)
        conn.commit()
        return jsonify({'message': 'Parking lot updated'})
    
@app.route('/api/parking_lots/<int:lot_id>', methods=['DELETE'])
@jwt_required()
def delete_lot(lot_id):
    claims = get_jwt()
    if claims.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT COUNT(*) as count FROM parking_spots WHERE lot_id = ? AND status = "O"', (lot_id,))
        if c.fetchone()['count'] > 0:
            return jsonify({'error': 'Cannot delete lot with occupied spots'}), 400
        c.execute('DELETE FROM parking_lots WHERE id = ?', (lot_id,))
        conn.commit()
        return jsonify({'message': 'Parking lot deleted'})

@app.route('/api/parking_spots', methods=['GET'])
@jwt_required()
def get_parking_spots():
    claims = get_jwt()
    if claims.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    lot_id = request.args.get('lot_id', type=int)
    status = request.args.get('status')
    with get_db() as conn:
        c = conn.cursor()
        query = '''
            SELECT s.id, s.lot_id, s.status, s.user_id, l.prime_location_name, u.full_name
            FROM parking_spots s
            JOIN parking_lots l ON s.lot_id = l.id
            LEFT JOIN users u ON s.user_id = u.id
            WHERE 1=1
        '''
        params = []
        if lot_id:
            query += ' AND s.lot_id = ?'
            params.append(lot_id)
        if status:
            query += ' AND s.status = ?'
            params.append(status)
        query += ' LIMIT 1000'
        c.execute(query, params)
        spots = [dict(row) for row in c.fetchall()]
        return jsonify(spots)

@app.route('/api/summary', methods=['GET'])
@jwt_required()
def get_summary():
    claims = get_jwt()
    if claims.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT l.prime_location_name, l.maximum_number_of_spots, 
                   COUNT(s.id) FILTER (WHERE s.status = 'O') as occupied_spots
            FROM parking_lots l
            LEFT JOIN parking_spots s ON l.id = s.lot_id
            GROUP BY l.id, l.prime_location_name, l.maximum_number_of_spots
        ''')
        rows = c.fetchall()
        summary = {
            'labels': [row['prime_location_name'] for row in rows],
            'total_spots': [row['maximum_number_of_spots'] for row in rows],
            'occupied_spots': [row['occupied_spots'] for row in rows]
        }
        return jsonify(summary)

@app.route('/api/book_spot/<int:lot_id>', methods=['POST'])
@jwt_required()
def book_spot(lot_id):
    user_id = get_jwt_identity()
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT id FROM parking_spots WHERE lot_id = ? AND status = "A" LIMIT 1', (lot_id,))
        spot = c.fetchone()
        if not spot:
            return jsonify({'error': 'No available spots in this lot'}), 400
        c.execute('SELECT price_per_hour FROM parking_lots WHERE id = ?', (lot_id,))
        price_per_hour = c.fetchone()
        if not price_per_hour:
            return jsonify({'error': 'Parking lot not found'}), 404
        parking_timestamp = datetime.now().isoformat()
        c.execute('INSERT INTO reservations (spot_id, user_id, parking_timestamp, total_price) VALUES (?, ?, ?, ?)',
                  (spot['id'], user_id, parking_timestamp, 0))
        reservation_id = c.lastrowid
        c.execute('UPDATE parking_spots SET status = "O", user_id = ? WHERE id = ?', (user_id, spot['id']))
        conn.commit()
        return jsonify({'message': 'Spot booked', 'reservation_id': reservation_id})
    
@app.route('/api/release_spot/<int:reservation_id>', methods=['POST'])
@jwt_required()
def release_spot(reservation_id):
    user_id = get_jwt_identity()
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT r.spot_id, s.lot_id, r.paid, r.parking_timestamp, l.price_per_hour 
            FROM reservations r 
            JOIN parking_spots s ON r.spot_id = s.id 
            JOIN parking_lots l ON s.lot_id = l.id 
            WHERE r.id = ? AND r.user_id = ? AND r.leaving_timestamp IS NULL
        ''', (reservation_id, user_id))
        reservation = c.fetchone()
        if not reservation:
            return jsonify({'error': 'Invalid reservation or already released'}), 400
        if not reservation['paid']:
            return jsonify({'error': 'Cannot release spot until payment is made'}), 400
        parking_time = datetime.fromisoformat(reservation['parking_timestamp'])
        leaving_time = datetime.now()
        hours = (leaving_time - parking_time).total_seconds() / 3600
        total_price = reservation['price_per_hour'] * max(1, round(hours))
        c.execute('UPDATE parking_spots SET status = "A", user_id = NULL WHERE id = ?', (reservation['spot_id'],))
        c.execute('UPDATE reservations SET leaving_timestamp = ?, total_price = ? WHERE id = ?',
                  (leaving_time.isoformat(), total_price, reservation_id))
        conn.commit()
        return jsonify({'message': 'Spot released'})
    
@app.route('/api/reservations/active', methods=['GET'])
@jwt_required()
def get_active_reservations():
    user_id = get_jwt_identity()
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT r.*, s.lot_id, l.prime_location_name, l.price_per_hour 
            FROM reservations r 
            JOIN parking_spots s ON r.spot_id = s.id 
            JOIN parking_lots l ON s.lot_id = l.id 
            WHERE r.user_id = ? AND r.leaving_timestamp IS NULL
        ''', (user_id,))
        reservations = [dict(row) for row in c.fetchall()]
        for r in reservations:
            parking_time = datetime.fromisoformat(r['parking_timestamp'])
            hours = (datetime.now() - parking_time).total_seconds() / 3600
            r['estimated_total_price'] = r['price_per_hour'] * max(1, round(hours))
        return jsonify(reservations)

@app.route('/api/reservations/past', methods=['GET'])
@jwt_required()
def get_past_reservations():
    user_id = get_jwt_identity()
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT r.*, s.lot_id, l.prime_location_name, l.price_per_hour 
            FROM reservations r 
            JOIN parking_spots s ON r.spot_id = s.id 
            JOIN parking_lots l ON s.lot_id = l.id 
            WHERE r.user_id = ? AND r.leaving_timestamp IS NOT NULL
        ''', (user_id,))
        reservations = [dict(row) for row in c.fetchall()]
        return jsonify(reservations)

@app.route('/api/user_chart', methods=['GET'])
@jwt_required()
def user_chart():
    user_id = get_jwt_identity()
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT parking_timestamp, total_price
            FROM reservations
            WHERE user_id = ? AND leaving_timestamp IS NOT NULL AND total_price IS NOT NULL
            ORDER BY parking_timestamp
        ''', (user_id,))
        rows = c.fetchall()
        chart_data = {
            'labels': [row['parking_timestamp'][:10] for row in rows],
            'costs': [float(row['total_price']) for row in rows]
        }
        return jsonify(chart_data)

@app.route('/api/monthly_report', methods=['GET'])
@jwt_required()
def monthly_report():
    user_id = get_jwt_identity()
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT r.*, s.lot_id, l.prime_location_name, l.price_per_hour 
            FROM reservations r 
            JOIN parking_spots s ON r.spot_id = s.id 
            JOIN parking_lots l ON s.lot_id = l.id 
            WHERE r.user_id = ? AND r.leaving_timestamp IS NOT NULL AND r.parking_timestamp >= ?
        ''', (user_id, (datetime.now() - timedelta(days=30)).isoformat()))
        reservations = [dict(row) for row in c.fetchall()]
        lot_counts = {}
        for r in reservations:
            lot_counts[r['prime_location_name']] = lot_counts.get(r['prime_location_name'], 0) + 1
        most_used_lot = max(lot_counts, key=lot_counts.get, default='None') if lot_counts else 'None'
        report_data = {
            'reservations': reservations,
            'most_used_lot': most_used_lot,
            'total_cost': float(sum(r['total_price'] for r in reservations if r['total_price'] is not None))
        }
        return jsonify(report_data)

@app.route('/api/cost_breakdown', methods=['GET'])
@jwt_required()
def cost_breakdown():
    user_id = get_jwt_identity()
    claims = get_jwt()
    with get_db() as conn:
        c = conn.cursor()
        # Include r.user_id in the SELECT clause
        query = '''
            SELECT r.id, r.user_id, r.parking_timestamp, r.leaving_timestamp, l.price_per_hour, 
                   r.total_price, l.prime_location_name
            FROM reservations r 
            JOIN parking_spots s ON r.spot_id = s.id 
            JOIN parking_lots l ON s.lot_id = l.id 
            WHERE r.leaving_timestamp IS NOT NULL
        '''
        params = []
        if claims.get('role') != 'admin':
            query += ' AND r.user_id = ?'
            params.append(user_id)
        query += ' ORDER BY r.parking_timestamp DESC'
        c.execute(query, params)
        reservations = []
        for row in c.fetchall():
            r = dict(row)
            # For non-admins, remove user_id from the response
            if claims.get('role') != 'admin':
                r.pop('user_id', None)
            if r['leaving_timestamp']:
                hours = (datetime.fromisoformat(r['leaving_timestamp']) - 
                         datetime.fromisoformat(r['parking_timestamp'])).total_seconds() / 3600
                r['hours_parked'] = max(1, round(hours))
            else:
                r['hours_parked'] = 0
            reservations.append(r)
        return jsonify(reservations)
    
from flask import jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime

@app.route('/api/pay', methods=['POST'])
@jwt_required()
def process_payment():
    user_id = get_jwt_identity()
    data = request.get_json()
    if not data.get('reservation_id') or not data.get('amount'):
        return jsonify({'error': 'Missing required fields'}), 400
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT r.*, l.price_per_hour 
            FROM reservations r 
            JOIN parking_spots s ON r.spot_id = s.id 
            JOIN parking_lots l ON s.lot_id = l.id 
            WHERE r.id = ? AND r.user_id = ? AND r.paid = 0 AND r.leaving_timestamp IS NULL
        ''', (data['reservation_id'], user_id))
        reservation = c.fetchone()
        if not reservation:
            return jsonify({'error': 'Invalid or already paid reservation'}), 400
        parking_time = datetime.fromisoformat(reservation['parking_timestamp'])
        current_time = datetime.now()
        hours = (current_time - parking_time).total_seconds() / 3600
        total_price = reservation['price_per_hour'] * max(1, round(hours))
        if round(float(data['amount']), 2) != round(total_price, 2):
            return jsonify({'error': 'Incorrect payment amount'}), 400
        # Mark payment as complete
        c.execute('UPDATE reservations SET paid = 1, total_price = ? WHERE id = ?', 
                 (total_price, data['reservation_id']))
        # Release the spot
        c.execute('UPDATE parking_spots SET status = "A", user_id = NULL WHERE id = ?', 
                 (reservation['spot_id'],))
        c.execute('UPDATE reservations SET leaving_timestamp = ? WHERE id = ?', 
                 (current_time.isoformat(), data['reservation_id']))
        conn.commit()
        return jsonify({'message': 'Payment processed and spot released successfully'})

@app.route('/api/send_daily_reminder', methods=['POST'])
@jwt_required()
def send_daily_reminder_route():
    claims = get_jwt()
    if claims.get('role') != 'admin':
        logger.error(f"Unauthorized access to /api/send_daily_reminder by user_id {get_jwt_identity()}: Admin access required")
        return jsonify({'error': 'Admin access required'}), 403
    logger.info(f"Processing daily reminders request for user_id {get_jwt_identity()}")
    from_email = 'karthikisop2@gmail.com'
    with get_db() as conn:
        c = conn.cursor()
        c.execute("SELECT email, full_name, id FROM users WHERE role = 'user'")
        users = [dict(row) for row in c.fetchall()]
        logger.info(f"Found {len(users)} users with role 'user' for sending daily reminders")
        for user in users:
            message = f"Dear {user['full_name']}, you have subscribed to daily parking reminders. Please book a parking spot if needed."
            logger.info(f"Queuing daily reminder email from {from_email} to {user['email']} for user {user['full_name']}")
            send_daily_reminder.delay(user['email'], message)
        logger.info(f"Completed queuing daily reminders for {len(users)} users")
        return jsonify({'message': 'Daily reminders queued'})

@app.route('/api/export_csv_async', methods=['POST'])
@jwt_required()
def export_csv_async_route():
    user_id = get_jwt_identity()
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT email FROM users WHERE id = ?', (user_id,))
        user = c.fetchone()
        if not user:
            logger.error(f"User not found for user_id {user_id} in export_csv_async")
            return jsonify({'error': 'User not found'}), 404
        logger.info(f"Queuing CSV export for user_id {user_id} to email {user['email']}")
        export_csv_async.delay(user_id, user['email'])
        return jsonify({'message': f"CSV export job queued, you will receive it via email {user['email']}"})

@app.route('/api/export_csv', methods=['GET'])
@jwt_required()
def export_csv():
    try:
        user_id = get_jwt_identity()
        with get_db() as conn:
            c = conn.cursor()
            c.execute('''
                SELECT r.id, r.parking_timestamp, r.leaving_timestamp, r.total_price, r.spot_id, s.lot_id, l.prime_location_name 
                FROM reservations r 
                JOIN parking_spots s ON r.spot_id = s.id 
                JOIN parking_lots l ON s.lot_id = l.id 
                WHERE r.user_id = ? AND r.leaving_timestamp IS NOT NULL
            ''', (user_id,))
            reservations = [dict(row) for row in c.fetchall()]
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['ID', 'Parking Timestamp', 'Leaving Timestamp', 'Cost', 'Spot ID', 'Lot ID', 'Location Name'])
            for r in reservations:
                writer.writerow([r['id'], r['parking_timestamp'], r['leaving_timestamp'], 
                                f"{r['total_price']:.2f}" if r['total_price'] is not None else '0.00', 
                                r['spot_id'], r['lot_id'], r['prime_location_name']])
            csv_data = output.getvalue()
            response = make_response(csv_data)
            response.headers['Content-Type'] = 'text/csv'
            response.headers['Access-Control-Allow-Origin'] = 'http://localhost:5173'
            return response
    except Exception as e:
        logger.error(f"Error in export_csv for user_id {get_jwt_identity()}: {str(e)}")
        response = make_response(jsonify({'error': 'Failed to export CSV'}), 500)
        response.headers['Access-Control-Allow-Origin'] = 'http://localhost:5173'
        return response

if __name__ == '__main__':
    init_db()
    migrate_db()
    app.run(debug=True, host='0.0.0.0', port=5000)