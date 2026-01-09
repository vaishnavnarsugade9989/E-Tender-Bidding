from flask import Flask, render_template, request, redirect, url_for, session, flash,jsonify
from flask_mysqldb import MySQL
from datetime import datetime, timedelta
import re
import requests
#from app import db  # Assuming 'db' is initialized in app.py
#from app.models import Message  # Assuming Message model is inside models.py


app = Flask(__name__)
app.secret_key = 'your-secret-key'

# MySQL Configuration
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'flask_users'

mysql = MySQL(app)
EMAIL_VERIFICATION_API_KEY = "cc1c07d6e87b72e1d419829d04a53bf2"
# Home Route
@app.route('/')
def home():
    if 'username' in session:
        return render_template("home.html", username=session['username'])
    return redirect(url_for("login"))  # Redirect to login if not logged in

# Login Route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        pwd = request.form['password']
        
        cur = mysql.connection.cursor()
        cur.execute('SELECT username, password FROM tbl_users WHERE username = %s', (username,))
        user = cur.fetchone()
        cur.close()

        if user and pwd == user[1]:  
            session['username'] = user[0]

            cur = mysql.connection.cursor()
            cur.execute('INSERT INTO login_logs (username, status) VALUES (%s, %s)', (username, 'Success'))
            mysql.connection.commit()
            cur.close()

            flash('Login successful!', 'success')  
            return redirect(url_for("home"))  # Redirect to home.html
        else:
            cur = mysql.connection.cursor()
            cur.execute('INSERT INTO login_logs (username, status) VALUES (%s, %s)', (username, 'Failed'))
            mysql.connection.commit()
            cur.close()

            flash('Invalid username or password', 'danger')  
            return redirect(url_for("login"))

    return render_template('login.html')

# Registration Route

    #return render_template("register.html")

# Logout Route
@app.route('/logout')
def logout():
    session.pop('username', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for("login"))

# Bid Route (Fixed)
@app.route('/bid', methods=['GET', 'POST'])
def bid():
    if request.method == 'POST':
        username = request.form['username']
        bid_price = request.form['bid_prize']
        tender_name=request.form['tender_name']
        cur = mysql.connection.cursor()

        # Check if username exists in tbl_users
        cur.execute("SELECT id FROM tbl_users WHERE username = %s", (username,))
        user = cur.fetchone()

        if not user:
            flash("Username not found! Please login or sign up.", "danger")
            cur.close()
            return redirect(url_for('login'))

        user_id = user[0]

        # Insert bid into bids table
        cur.execute("INSERT INTO bids (username, bid_price,tender_name) VALUES (%s, %s,%s)", (username, bid_price,tender_name))
        mysql.connection.commit()
        cur.close()
  
        flash("Your bid has been submitted successfully!", "success")
        return redirect(url_for("home"))

    return render_template("bid.html")

@app.route('/create_tender', methods=['GET', 'POST'])
def create_tender():
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']

        if not title or not description:
            flash("All fields are required!", "danger")
            return redirect(url_for("create_tender"))

        try:
            cur = mysql.connection.cursor()
            cur.execute("INSERT INTO tenders (title, description) VALUES (%s, %s)", (title, description))
            mysql.connection.commit()
            cur.close()

            flash("Tender created successfully!", "success")
            return redirect(url_for("view_tenders"))
        except Exception as e:
            flash(f"Error: {str(e)}", "danger")

    return render_template("create_tender.html")


@app.route('/tenders')
def view_tenders():
    cur = mysql.connection.cursor()

    # Remove tenders older than 3 months
    cur.execute("DELETE FROM tenders WHERE created_at < NOW() - INTERVAL 90 DAY")
    mysql.connection.commit()

    # Fetch all tenders that are still valid
    cur.execute("SELECT id, title, description, created_at FROM tenders WHERE created_at >= NOW() - INTERVAL 90 DAY")
    tenders = cur.fetchall()
    cur.close()

    # Process tenders and add deadline
    processed_tenders = []
    for tender in tenders:
        tender_id, title, description, created_at = tender
        deadline = created_at + timedelta(days=90)  # Set deadline 3 months after creation
        processed_tenders.append((tender_id, title, description, created_at, deadline.strftime('%Y-%m-%d %H:%M:%S')))

    return render_template('tenders.html', tenders=processed_tenders)

import re  # Import regex for email validation

def verify_email(email):
    """Check if an email exists using MailboxLayer API."""
    api_url = f"http://apilayer.net/api/check?access_key={EMAIL_VERIFICATION_API_KEY}&email={email}"
    response = requests.get(api_url)
    
    if response.status_code == 200:
        data = response.json()
        if data.get("format_valid") and data.get("smtp_check"):
            return True
    return False

@app.route('/check_email', methods=['GET'])
def check_email():
    """API route to check email validity in real-time."""
    email = request.args.get('email')
    if not email:
        return jsonify({"status": "error", "message": "No email provided"}), 400

    if verify_email(email):
        return jsonify({"status": "valid"})
    else:
        return jsonify({"status": "invalid"})

@app.route('/vendor_signup', methods=['GET', 'POST'])
def vendor_signup():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        pwd = request.form.get('password')

        # Email format validation
        email_pattern = r'^[a-zA-Z0-9_.+-]+@gmail\.com$'
        if not re.match(email_pattern, email):
            flash("Please enter a valid Gmail address!", "danger")
            return redirect(url_for("vendor_signup"))

        # Check if email exists using MailboxLayer API
        if not verify_email(email):
            flash("The email address does not exist! Please enter a valid email.", "danger")
            return redirect(url_for("vendor_signup"))

        cur = mysql.connection.cursor()

        # Check if vendor already exists
        cur.execute("SELECT * FROM vendors WHERE email = %s", (email,))
        existing_vendor = cur.fetchone()

        if existing_vendor:
            flash("Email already registered! Please login.", "warning")
            cur.close()
            return redirect(url_for("vendor_login"))

        # Insert new vendor into database
        cur.execute("INSERT INTO vendors (username, email, password) VALUES (%s, %s, %s)", (username, email, pwd))
        mysql.connection.commit()
        cur.close()

        session['username'] = username
        flash("Registration successful! You are now logged in.", "success")
        return redirect(url_for("create_tender"))

    return render_template("vsignup.html")

@app.route('/vendor_login', methods=['GET', 'POST'])
def vendor_login():
    if request.method == 'POST':
        print(request.form)  # Debugging: Print form data

        email = request.form.get('email')
        pwd = request.form.get('password')

        if not email or not pwd:
            flash("All fields are required!", "danger")
            return redirect(url_for("vendor_login"))

        cur = mysql.connection.cursor()

        # Check if vendor exists
        cur.execute("SELECT username, password FROM vendors WHERE email = %s", (email,))
        vendor = cur.fetchone()

        if vendor:
            if pwd == vendor[1]:  # Check if password matches (should hash-check)
                session['username'] = vendor[0]
                flash("Login successful!", "success")
                return redirect(url_for("create_tender"))  # Redirect to create_tender.html
            else:
                flash("Incorrect password!", "danger")
                cur.close()
                return redirect(url_for("vendor_login"))
        else:
            flash("No account found with this email. Please sign up.", "warning")
            cur.close()
            return redirect(url_for("vendor_signup"))

    return render_template("vlogin.html")
@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')

        if not name or not email or not message:
            flash("All fields are required!", "danger")
            return redirect(url_for('contact'))

        # Store feedback in MySQL
        try:
            cur = mysql.connection.cursor()
            cur.execute("INSERT INTO feedback (name, email, message) VALUES (%s, %s, %s)", (name, email, message))
            mysql.connection.commit()
            cur.close()

            flash("Your feedback has been recorded successfully!", "success")
        except Exception as e:
            flash("An error occurred while saving feedback!", "danger")
            print(f"Database Error: {e}")  # Debugging
        return redirect(url_for('contact'))

    return render_template("contact.html")

    #return render_template("contact.html")
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        pwd = request.form['password']

        # Email format validation
        email_pattern = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
        if not re.match(email_pattern, email):
            flash("Please enter a valid email address!", "danger")
            return redirect(url_for("register"))

        # Check if email exists using MailboxLayer API
        if not verify_email(email):
            flash("The email address does not exist! Please enter a valid email.", "danger")
            return redirect(url_for("register"))

        cur = mysql.connection.cursor()

        # Check if user already exists
        cur.execute("SELECT * FROM tbl_users WHERE email = %s", (email,))
        existing_user = cur.fetchone()

        if existing_user:
            flash("Email is already registered! Please log in.", "warning")
            cur.close()
            return redirect(url_for("login"))

        # Insert user into database
        cur.execute("INSERT INTO tbl_users (username, email, password) VALUES (%s, %s, %s)", (username, email, pwd))
        mysql.connection.commit()
        cur.close()

        session['username'] = username
        flash("Registration successful! You are now logged in.", "success")
        return redirect(url_for("home"))

    return render_template("register.html")

@app.route('/about')
def about():
    return render_template("about.html")

@app.route('/chat')
def chat():
    if 'username' not in session:
        return redirect(url_for("login"))
    
    cur = mysql.connection.cursor()
    cur.execute("SELECT DISTINCT username FROM vendors")  # Fetch all vendor companies
    vendors = [row[0] for row in cur.fetchall()]
    cur.close()

    return render_template("chat.html", vendors=vendors)

# Send Message
@app.route('/send_message', methods=['POST'])
def send_message():
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 403

    sender = session['username']
    receiver = request.form['receiver']
    message = request.form['message']

    if not receiver or not message:
        return jsonify({'status': 'error', 'message': 'All fields are required'})

    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO chat_messages (sender, receiver, message) VALUES (%s, %s, %s)", (sender, receiver, message))
    mysql.connection.commit()
    cur.close()

    return jsonify({'status': 'success', 'message': 'Message sent'})

# Fetch Messages
@app.route('/get_messages', methods=['GET'])
def get_messages():
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 403

    user = session['username']
    receiver = request.args.get('receiver')

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT sender, receiver, message, timestamp, is_read FROM chat_messages
        WHERE (sender = %s AND receiver = %s) OR (sender = %s AND receiver = %s)
        ORDER BY timestamp ASC
    """, (user, receiver, receiver, user))

    messages = [{
        'sender': row[0], 'receiver': row[1], 'message': row[2],
        'timestamp': row[3].strftime('%Y-%m-%d %H:%M:%S'), 'is_read': row[4]
    } for row in cur.fetchall()]

    # Mark messages as read when user opens the chat
    cur.execute("""
        UPDATE chat_messages SET is_read = 1 
        WHERE sender = %s AND receiver = %s AND is_read = 0
    """, (receiver, user))
    mysql.connection.commit()
    cur.close()

    return jsonify(messages)
@app.route('/mark_messages_read', methods=['POST'])
def mark_messages_read():
    if 'username' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 403

    sender = request.form['sender']
    receiver = session['username']

    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE chat_messages SET is_read = 1 
        WHERE sender = %s AND receiver = %s AND is_read = 0
    """, (sender, receiver))
    mysql.connection.commit()
    cur.close()

    return jsonify({'status': 'success'})

@app.route('/check_new_messages', methods=['GET'])
def check_new_messages():
    if 'username' not in session:
        return jsonify([])  # Return empty list if not logged in

    username = session['username']

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT sender, COUNT(*) as count FROM chat_messages 
        WHERE receiver = %s AND is_read = 0
        GROUP BY sender
    """, (username,))
    
    new_messages = [{'sender': row[0], 'count': row[1]} for row in cur.fetchall()]
    cur.close()
    
    return jsonify(new_messages)
@app.route('/check_unread_messages')
def check_unread_messages():
    if 'username' not in session:
        return jsonify([])  # No messages if not logged in

    username = session['username']

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT sender, COUNT(*) as unread_count 
        FROM chat_messages 
        WHERE receiver = %s AND is_read = 0 
        GROUP BY sender
    """, (username,))
    
    unread_messages = [{'vendor': row[0], 'unread_count': row[1]} for row in cur.fetchall()]
    cur.close()
    
    return jsonify(unread_messages)

if __name__ == '__main__':
    app.run(debug=True)
