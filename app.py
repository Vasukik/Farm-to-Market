import subprocess
import os
import sqlite3
import smtplib
import random
from flask import Flask, jsonify, render_template, request, redirect, session, flash, url_for
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder='static')
app.secret_key = 'agri_secret'
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

import sqlite3

def init_db():
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()

    # Farmers table
    c.execute('''CREATE TABLE IF NOT EXISTS farmers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        age INTEGER,
        password TEXT,
        email TEXT,
        mobile TEXT,
        location TEXT,
        otp TEXT,
        is_verified INTEGER DEFAULT 0
    )''')

    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        mobile TEXT,
        location TEXT,
        password TEXT
    )''')

    # Products table
    c.execute('''
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        farmer_id INTEGER,
        name TEXT,
        image TEXT,
        quantity INTEGER,
        price REAL,
        quality TEXT,
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
''')


    # Orders table
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        product_id INTEGER,
        quantity INTEGER,
        total_price REAL,
        status TEXT DEFAULT 'Pending'
    )''')

    # Feedbacks table
    c.execute('''CREATE TABLE IF NOT EXISTS feedbacks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        message TEXT,
        sentiment TEXT
    )''')

    # Deliveries table
    c.execute('''CREATE TABLE IF NOT EXISTS deliveries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        delivery_status TEXT DEFAULT 'Waiting'
    )''')

    # Equipment table
    c.execute('''CREATE TABLE IF NOT EXISTS equipment (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        rent_price REAL,
        time_limit TEXT,
        cultivate_type TEXT,
        image TEXT,
        description TEXT
    )''')

    # Equipment Rentals table
    c.execute('''CREATE TABLE IF NOT EXISTS equipment_rentals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT,
        user_contact TEXT,
        equipment_id INTEGER,
        rent_date TEXT,
        FOREIGN KEY (equipment_id) REFERENCES equipment(id)
    )''')

    conn.commit()
    conn.close()


# Send OTP to email
def send_otp(email, real_otp):
    sender = "daminmain@gmail.com"
    password = "kpqtxqskedcykwjz"
    subject = "Agri Project OTP"
    body = f"Your OTP for registration is {real_otp}"
    
    msg = f"Subject: {subject}\n\n{body}"
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, password)
            server.sendmail(sender, email, msg)
    except Exception as e:
        print("Email error:", e)

# Routes
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.form
        otp = str(random.randint(1000, 9999))
        conn = sqlite3.connect('agri.db')
        c = conn.cursor()
        # Add 'is_verified' column, default 0
        c.execute("""INSERT INTO farmers 
                     (username, age, password, email, mobile, location, otp, is_verified) 
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                  (data['username'], data['age'], data['password'], data['email'], data['mobile'], data['location'], otp, 0))
        conn.commit()
        conn.close()
        send_otp(data['email'], otp)
        session['email_to_verify'] = data['email']
        flash("OTP sent to your email! Please verify.")
        return redirect('/verify_otp')
    return render_template('register.html')


@app.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    if 'email_to_verify' not in session:
        return redirect('/register')
    
    if request.method == 'POST':
        entered_otp = request.form['otp']
        email = session['email_to_verify']
        
        conn = sqlite3.connect('agri.db')
        c = conn.cursor()
        c.execute("SELECT otp FROM farmers WHERE email=?", (email,))
        real_otp = c.fetchone()

        print(f"Entered OTP: {entered_otp}, DB OTP: {real_otp}")  # Debug

        if real_otp and entered_otp.strip() == str(real_otp[0]).strip():
            c.execute("UPDATE farmers SET is_verified=1 WHERE email=?", (email,))
            conn.commit()
            conn.close()
            session.pop('email_to_verify', None)
            flash("OTP verified! You can now login.")
            return redirect('/login')
        else:
            flash("Invalid OTP. Try again.")
            conn.close()
    return render_template('verify_otp.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        uname = request.form['username']
        pwd = request.form['password']
        conn = sqlite3.connect('agri.db')
        c = conn.cursor()
        c.execute("SELECT id, is_verified FROM farmers WHERE username=? AND password=?", (uname, pwd))
        user = c.fetchone()
        conn.close()
        if user:
            if user[1] == 1:
                session['farmer_id'] = user[0]
                return redirect('/dashboard')
            else:
                flash("Please verify your email via OTP before logging in.")
        else:
            flash("Invalid credentials.")
    return render_template('login.html')


@app.route('/dashboard')
def dashboard():
    if 'farmer_id' not in session:
        return redirect('/login')
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE farmer_id=?", (session['farmer_id'],))
    products = c.fetchall()
    conn.close()
    return render_template('dashboard.html', products=products)

@app.route('/add_product', methods=['GET', 'POST'])
def add_product():
    if request.method == 'POST':
        data = request.form
        file = request.files['image']
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)

        conn = sqlite3.connect('agri.db')
        c = conn.cursor()
        c.execute("INSERT INTO products (farmer_id, name, image, quantity, price) VALUES (?, ?, ?, ?, ?)",
                  (session['farmer_id'], data['name'], filename, data['quantity'], data['price']))
        conn.commit()
        conn.close()
        return redirect('/dashboard')
    return render_template('add_product.html')


ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_product(id):
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    
    if request.method == 'POST':
        data = request.form
        image = request.files.get('image')
        filename = None

        # Handle image upload
        if image and allowed_file(image.filename):
            filename = secure_filename(image.filename)
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            c.execute("""
                UPDATE products
                SET name=?, quantity=?, price=?, image=?, quality=?, last_updated=?
                WHERE id=?
            """, (data['name'], data['quantity'], data['price'], filename, data.get('quality', None), datetime.now(), id))
        else:
            c.execute("""
                UPDATE products
                SET name=?, quantity=?, price=?, quality=?, last_updated=?
                WHERE id=?
            """, (data['name'], data['quantity'], data['price'], data.get('quality', None), datetime.now(), id))

        conn.commit()
        conn.close()
        return redirect('/dashboard')
    
    # Fetch the product details to populate the form
    c.execute("SELECT * FROM products WHERE id=?", (id,))
    product = c.fetchone()
    conn.close()
    
    return render_template('edit_product.html', product=product)

@app.route('/farmer/profile/<int:farmer_id>')
def view_farmer_profile(farmer_id):
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()

    # Get farmer details
    c.execute("SELECT * FROM farmers WHERE id = ?", (farmer_id,))
    farmer = c.fetchone()

    # Get all products by this farmer
    c.execute("SELECT name, image, quantity, price, quality FROM products WHERE farmer_id = ?", (farmer_id,))
    products = c.fetchall()

    conn.close()
    return render_template('farmer_profile.html', farmer=farmer, products=products)



@app.route('/delete/<int:id>')
def delete_product(id):
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    c.execute("DELETE FROM products WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect('/dashboard')


import smtplib
from email.mime.text import MIMEText
import sqlite3
import datetime

def send_alert_email(to_email, product_name):
    msg = MIMEText(f"Reminder: Please update the quality of your product '{product_name}'.")
    msg['Subject'] = 'Quality Update Reminder'
    msg['From'] = 'your_email@example.com'
    msg['To'] = to_email

    with smtplib.SMTP('smtp.example.com', 587) as server:
        server.starttls()
        server.login('daminmain@gmail.com', 'kpqtxqskedcykwjz')
        server.send_message(msg)

def check_product_quality_update():
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    threshold_time = datetime.datetime.now() - datetime.timedelta(hours=24)

    c.execute('''
        SELECT p.id, p.name, p.last_updated, f.email
        FROM products p
        JOIN farmers f ON p.farmer_id = f.id
        WHERE p.last_updated < ?
    ''', (threshold_time,))
    
    outdated_products = c.fetchall()
    conn.close()

    for prod_id, name, last_updated, email in outdated_products:
        send_alert_email(email, name)

def send_alert_emails():
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    c.execute("SELECT id, farmer_id, last_updated FROM products")
    now = datetime.now()

    for pid, farmer_id, last_updated in c.fetchall():
        last = datetime.strptime(last_updated, '%Y-%m-%d %H:%M:%S')
        if now - last > timedelta(hours=24):
            # Get farmer's email
            c.execute("SELECT email FROM farmers WHERE id=?", (farmer_id,))
            email = c.fetchone()
            if email:
                send_email(email[0], "Please update your product's quality")

    conn.close()

def send_email(to, message):
    # Use your preferred email method or SMTP here
    print(f"Sending to {to}: {message}")

@app.route('/user_register', methods=['GET', 'POST'])
def user_register():
    if request.method == 'POST':
        data = request.form
        conn = sqlite3.connect('agri.db')
        c = conn.cursor()
        c.execute("INSERT INTO users (name, email, mobile, location, password) VALUES (?, ?, ?, ?, ?)",
                  (data['name'], data['email'], data['mobile'], data['location'], data['password']))
        conn.commit()
        conn.close()
        flash("Registration successful!")
        return redirect('/user_login')
    return render_template('user_register.html')

@app.route('/user_login', methods=['GET', 'POST'])
def user_login():
    if request.method == 'POST':
        data = request.form
        conn = sqlite3.connect('agri.db')
        c = conn.cursor()
        c.execute("SELECT id FROM users WHERE email=? AND password=?", (data['email'], data['password']))
        user = c.fetchone()
        conn.close()
        if user:
            session['user_id'] = user[0]
            return redirect('/user_dashboard')
        else:
            flash("Invalid credentials")
    return render_template('user_login.html')

import sqlite3
from flask import Flask, render_template, request, redirect, session, flash, url_for
import smtplib

def send_email(to_email, subject, message):
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        sender_email = "daminmain@gmail.com"
        sender_password = "kpqtxqskedcykwjz"
        server.login(sender_email, sender_password)
        email_message = f"Subject: {subject}\n\n{message}"
        server.sendmail(sender_email, to_email, email_message)
        server.quit()
    except Exception as e:
        print("Email error:", e)

@app.route('/user_dashboard')
def user_dashboard():
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    c.execute("SELECT * FROM products")
    products = c.fetchall()
    conn.close()
    return render_template('user_dashboard.html', products=products)

@app.route('/buy/<int:pid>', methods=['GET', 'POST'])
def buy(pid):
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE id=?", (pid,))
    product = c.fetchone()
    conn.close()

    if request.method == 'POST':
        qty = int(request.form['quantity'])
        total = qty * float(product[5])+50
        session['order'] = {'pid': pid, 'qty': qty, 'total': total}
        return redirect('/payment')

    return render_template('buy_product.html', product=product)

@app.route('/payment', methods=['GET', 'POST'])
def payment():
    if request.method == 'POST':
        order = session['order']
        user_id = session.get('user_id')

        conn = sqlite3.connect('agri.db')
        c = conn.cursor()

        # Get available quantity
        c.execute("SELECT quantity FROM products WHERE id=?", (order['pid'],))
        available = c.fetchone()[0]
        if order['qty'] > available:
            conn.close()
            flash("Not enough stock available!")
            return redirect('/user_dashboard')

        # Insert order
        c.execute("INSERT INTO orders (user_id, product_id, quantity, total_price, status) VALUES (?, ?, ?, ?, ?)",
                  (user_id, order['pid'], order['qty'], order['total'], 'Pending'))

        # Reduce stock
        c.execute("UPDATE products SET quantity = quantity - ? WHERE id = ?", (order['qty'], order['pid']))

        # Get last inserted order id
        order_id = c.lastrowid

        # Insert into deliveries
        c.execute("INSERT INTO deliveries (order_id, delivery_status) VALUES (?, ?)", (order_id, 'Waiting'))

        conn.commit()
        conn.close()
        flash("Order Placed Successfully!")
        return redirect('/user_dashboard')

    return render_template('payment.html', order=session.get('order'))

@app.route('/delivery_login', methods=['GET', 'POST'])
def delivery_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Hardcoded credentials for delivery person
        if username == 'delivery' and password == '123456':
            session['delivery_logged_in'] = True
            return redirect('/accepted_orders')  # Redirect to delivery dashboard after successful login
        else:
            flash("Invalid username or password")
            return redirect('/delivery_login')  # Stay on the login page if credentials are wrong
    
    return render_template('delivery_login.html')

@app.route('/delivery_orders', methods=['GET', 'POST'])
def delivery_orders():
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    c.execute("""SELECT d.id, o.id as order_id, u.email, p.name, o.quantity, o.total_price, d.delivery_status 
                 FROM orders o 
                 JOIN users u ON o.user_id=u.id 
                 JOIN products p ON o.product_id=p.id
                 JOIN deliveries d ON o.id=d.order_id""")
    orders = c.fetchall()
    conn.close()
    return render_template('delivery_orders.html', orders=orders)

@app.route('/delivery_action/<int:delivery_id>/<action>')
def delivery_action(delivery_id, action):
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()

    c.execute("UPDATE deliveries SET delivery_status=? WHERE id=?", (action.capitalize(), delivery_id))

    c.execute("""SELECT u.email FROM deliveries d 
                 JOIN orders o ON d.order_id=o.id 
                 JOIN users u ON o.user_id=u.id 
                 WHERE d.id=?""", (delivery_id,))
    user_email = c.fetchone()[0]

    c.execute("SELECT email FROM users LIMIT 1")  # Just fetching the first user as admin (modify as needed)
    admin_email = c.fetchone()[0]

    conn.commit()
    conn.close()

    # Send mail to user if delivery is accepted
    if action.lower() == "accepted":
        subject = "Your Order Has Been Accepted"
        message = f"Good news! Your order with ID {delivery_id} has been accepted by the delivery team."
        # Send to user
        send_email(user_email, subject, message)
        print(f"Sent email to user: {user_email}, Subject: {subject}, Message: {message}")

    # Send mail to admin about delivery action
    admin_subject = f"Delivery Action: {action.capitalize()}"
    admin_message = f"Delivery with ID {delivery_id} has been {action}ed. Please review the status."
    # Send to admin
    send_email(admin_email, admin_subject, admin_message)
    print(f"Sent email to admin: {admin_email}, Subject: {admin_subject}, Message: {admin_message}")

    flash(f"Delivery status {action}ed, user and admin notified!")
    return redirect('/delivery_orders')


@app.route('/order_status/<int:order_id>/<status>', methods=['GET'])
def update_order_status(order_id, status):
    # Check if the status is either "Accepted" or "Rejected"
    if status not in ['Accepted', 'Rejected']:
        return "Invalid status", 400
    
    # Connect to the database
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()

    # Update the order status in the database
    c.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))

    # Get user email based on order
    c.execute("SELECT u.email FROM orders o JOIN users u ON o.user_id=u.id WHERE o.id=?", (order_id,))
    user_email = c.fetchone()[0]

    # Get admin email to notify (getting the first user as admin)
    c.execute("SELECT email FROM users LIMIT 1")
    admin_email = c.fetchone()[0]

    conn.commit()
    conn.close()

    # Send mail to the user if order is accepted
    if status == "Accepted":
        subject = "Your Order Has Been Accepted"
        message = f"Your order with ID {order_id} has been accepted. Please check your delivery status."
        # Send to user
        send_email(user_email, subject, message)
        print(f"Sent email to user: {user_email}, Subject: {subject}, Message: {message}")

    # Send mail to the admin
    admin_subject = f"Order {status}: {order_id}"
    admin_message = f"Order with ID {order_id} has been updated to {status}. Please review the status."
    # Send to admin
    send_email(admin_email, admin_subject, admin_message)
    print(f"Sent email to admin: {admin_email}, Subject: {admin_subject}, Message: {admin_message}")

    return f"Order {order_id} status updated to {status}", 200



def get_bot_response(user_message):
    user_message = user_message.lower()

    if 'product' in user_message:
        return "We have a wide range of agricultural products. You can browse them on the dashboard. Just choose a category to view products."
    elif 'order' in user_message:
        return "To place an order, go to the product page, select a product, choose the quantity, and proceed to checkout. You can pay via various payment methods."
    elif 'status' in user_message:
        return "You can check your order status in the 'My Orders' section. There, you can see the progress of your orders, whether they are pending, processed, or delivered."
    elif 'help' in user_message:
        return "I'm here to help! You can ask me about products, orders, delivery status, payment options, or anything related to the system."
    elif 'payment' in user_message:
        return "We support various payment methods including credit cards, debit cards, PayPal, and bank transfers. You can choose your preferred method during checkout."
    elif 'delivery' in user_message:
        return "Once your order is processed, it will be delivered to your address. You can track the delivery status in 'My Orders'. If you need assistance, feel free to ask!"
    elif 'address' in user_message:
        return "You can update your delivery address in your profile settings. Go to 'My Account' and edit your address there."
    elif 'contact' in user_message or 'support' in user_message:
        return "If you need support, you can contact us at support@agri.com or call us at 1-800-AGRI-SUPPORT. We are happy to assist you!"
    elif 'cancel' in user_message:
        return "If you wish to cancel your order, go to 'My Orders' and select the order you want to cancel. If it has already been shipped, please contact support."
    elif 'return' in user_message:
        return "To initiate a return, go to 'My Orders', select the order you want to return, and follow the instructions. If you're facing any issues, please reach out to support."
    elif 'account' in user_message:
        return "You can manage your account details, including password, email, and contact information, by visiting your 'Account Settings' page."
    elif 'tracking' in user_message:
        return "You can track your order in the 'My Orders' section. If your order is out for delivery, you'll see a live tracking link there."
    elif 'shipping' in user_message:
        return "Shipping costs depend on your location and the size of the order. You can view the shipping charges during checkout before finalizing your order."
    elif 'feedback' in user_message:
        return "We value your feedback! You can leave feedback about your experience by going to the 'Feedback' section of your profile or by responding to our post-delivery survey."
    elif 'discount' in user_message or 'coupon' in user_message:
        return "We periodically offer discounts and promo codes. Keep an eye on our announcements or subscribe to our newsletter to get the latest offers."
    elif 'hours' in user_message:
        return "Our business hours are from 9 AM to 6 PM, Monday to Friday. We are closed on weekends, but you can always reach out to support for urgent queries."
    elif 'refund' in user_message:
        return "Refunds are processed according to our return policy. If your return request is approved, you will receive your refund within 5-7 business days."
    elif 'order confirmation' in user_message:
        return "After placing your order, you will receive an email with an order confirmation. If you didn't receive it, please check your spam folder or contact support."
    elif 'thank you' in user_message:
        return "You're welcome! Let me know if you need anything else. I'm here to assist you."
    elif 'bye' in user_message or 'goodbye' in user_message:
        return "Goodbye! Feel free to come back anytime. Have a great day!"
    else:
        return "Sorry, I didn't understand that. Can you please ask something else? If you're unsure, try asking for 'help'!"


@app.route('/guid')
def guid():
    return render_template('guid.html')  # Home page where you can link to the chatbot

@app.route('/guidchat', methods=['GET'])
def guidchat():
    user_message = request.args.get('message')
    if user_message:
        bot_reply = get_bot_response(user_message)
        return jsonify({'reply': bot_reply})
    else:
        return jsonify({'reply': "Sorry, I didn't understand that. Could you rephrase?"}), 400

import openpyxl
import random
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from statsmodels.tsa.arima.model import ARIMA
import pandas as pd
import numpy as np


def generate_supermarket_dataset(num_rows):
    product_names = {
        "Apple": "https://cdn.britannica.com/22/187222-050-07B17FB6/apples-on-a-tree-branch.jpg",
        "Banana": "https://m.media-amazon.com/images/I/51er-XN0jFL._AC_UF1000,1000_QL80_.jpg",
        "Milk": "https://dairynutrition.ca/sites/dairynutrition/files/styles/full_width_large/public/shutterstock_4305538_1182x788px_0.jpg?itok=iXDEsfsk",
        "Eggs": "https://cdn.britannica.com/94/151894-050-F72A5317/Brown-eggs.jpg",
        "Rice": "https://static.toiimg.com/thumb/msid-106867601,width-400,resizemode-4/106867601.jpg"
    }
    categories = ["Fruits", "Dairy", "Grains", "Meat", "Health", "Personal Care", "Groceries"]
    suppliers = ["Supplier A", "Supplier B", "Supplier C", "Supplier D", "Supplier E"]

    wb = openpyxl.Workbook()
    sheet = wb.active
    sheet.title = "Inventory"
    headers = ['Product ID', 'Product Name', 'Category', 'Price', 'Quantity in Stock', 'Quantity Sold', 'Total Sales', 'Reorder Level', 'Supplier', 'Last Restocked', 'Next Restock Date', 'Image URL']
    sheet.append(headers)

    products = []  # ✅ Add a list to store product data

    for product_id in range(1, num_rows + 1):
        product_name = random.choice(list(product_names.keys()))
        image_url = product_names[product_name]
        category = random.choice(categories)
        price = round(random.uniform(0.5, 10.0), 2)
        quantity_in_stock = random.randint(20, 200)
        quantity_sold = random.randint(0, 50)
        reorder_level = random.randint(10, 50)
        supplier = random.choice(suppliers)
        last_restocked = (datetime.now() - timedelta(days=random.randint(1, 30))).strftime('%Y-%m-%d')
        next_restock_date = (datetime.strptime(last_restocked, '%Y-%m-%d') + timedelta(days=random.randint(5, 10))).strftime('%Y-%m-%d')
        total_sales = quantity_sold * price

        product_data = [product_id, product_name, category, price, quantity_in_stock, quantity_sold, total_sales, reorder_level, supplier, last_restocked, next_restock_date, image_url]
        products.append(product_data)  # ✅ Store in list
        sheet.append(product_data)

    return wb, products
# ----------------- ARIMA Demand Forecasting -----------------
def forecast_demand(product_id):
    

    sales_data = [random.randint(10, 50) for _ in range(30)]
    sales_series = pd.Series(sales_data)
    model = ARIMA(sales_series, order=(5, 1, 0))
    model_fit = model.fit()
    forecast = model_fit.forecast(steps=7)
    
    return forecast.tolist()

num_rows = 1000
wb, products = generate_supermarket_dataset(num_rows)
output_file = 'synthetic_supermarket_inventory_1000_openpyxl.xlsx'
wb.save(output_file)

# Function to perform demand forecasting using ARIMA
def forecast_demand(product_sales):
    sales_data = pd.Series(product_sales)
    model = ARIMA(sales_data, order=(5, 1, 0))
    model_fit = model.fit()
    forecast = model_fit.forecast(steps=7)
    return forecast.tolist()


@app.route('/id')
def index():
    return render_template('pindex.html', products=products)

@app.route('/product/<int:product_id>')

def product_details(product_id):
    product = next((p for p in products if p[0] == product_id), None)
    if product:
        product_sales = [random.randint(0, 50) for _ in range(30)]
        forecast = forecast_demand(product_sales)
        return render_template('product_details.html', product=product, forecast=forecast)
    else:
        return f"Product with ID {product_id} not found."


@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        uname = request.form['username']
        pwd = request.form['password']
        if uname == 'admin' and pwd == 'admin123':
            session['admin'] = True
            return redirect('/admin_dashboard')
        else:
            flash("Invalid admin credentials")
    return render_template('admin_login.html')

@app.route('/admin_dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect('/admin_login')

    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    
    c.execute("SELECT * FROM farmers")
    farmers = c.fetchall()
    
    c.execute("SELECT * FROM users")
    users = c.fetchall()
    
    c.execute("SELECT * FROM products")
    products = c.fetchall()
    
    c.execute("SELECT * FROM orders")
    orders = c.fetchall()
    
    c.execute("SELECT * FROM deliveries")
    deliveries = c.fetchall()

    conn.close()
    
    return render_template('admin_dashboard.html', farmers=farmers, users=users,
                           products=products, orders=orders, deliveries=deliveries)


@app.route('/admin/delete/<table>/<int:record_id>')
def delete_record(table, record_id):
    if 'admin' not in session:
        return redirect('/admin_login')

    allowed_tables = {
        'farmers': 'id',
        'users': 'id',
        'products': 'id',
        'orders': 'id',
        'deliveries': 'id'
    }

    if table in allowed_tables:
        try:
            conn = sqlite3.connect('agri.db')
            c = conn.cursor()
            # Secure: avoid full dynamic SQL by checking table name
            sql = f"DELETE FROM {table} WHERE {allowed_tables[table]} = ?"
            c.execute(sql, (record_id,))
            conn.commit()
            flash(f"{table.capitalize()} record deleted.")
        except sqlite3.Error as e:
            flash(f"Database error: {e}")
        finally:
            conn.close()
    else:
        flash("Invalid table name.")

    return redirect('/admin_dashboard')



from flask import Flask, render_template, request, redirect, url_for
from flask_mail import Mail, Message
import os


app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'daminmain@gmail.com'  # Use your admin email
app.config['MAIL_PASSWORD'] = 'kpqtxqskedcykwjz'  # Use your email password
app.config['MAIL_DEFAULT_SENDER'] = 'your_email@gmail.com'

mail = Mail(app)

@app.route('/feedback')
def feedback_form():
    return render_template('feedback_form.html')


from textblob import TextBlob

@app.route('/submit_feedback', methods=['POST'])
def submit_feedback():
    name = request.form['name']
    email = request.form['email']
    message = request.form['message']

    # Sentiment Analysis
    sentiment_score = TextBlob(message).sentiment.polarity
    sentiment = 'Positive' if sentiment_score > 0 else 'Negative' if sentiment_score < 0 else 'Neutral'

    # Store feedback in SQLite with sentiment
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    c.execute("INSERT INTO feedbacks (name, email, message, sentiment) VALUES (?, ?, ?, ?)",
              (name, email, message, sentiment))
    conn.commit()
    conn.close()

    # Send email to admin
    try:
        msg = Message("New Feedback Received",
                      sender='your_email@example.com',
                      recipients=['pro56work@gmail.com'],
                      body=f"Name: {name}\nEmail: {email}\nMessage:\n{message}\nSentiment: {sentiment}")
        mail.send(msg)
    except Exception as e:
        return f"Error sending email: {e}"

    return redirect(url_for('thank_you'))

@app.route('/admin/view_feedback')
def view_feedback():
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    c.execute("SELECT name, email, message, sentiment FROM feedbacks")
    feedbacks = c.fetchall()

    # Count sentiment types
    c.execute("SELECT sentiment, COUNT(*) FROM feedbacks GROUP BY sentiment")
    sentiment_data = dict(c.fetchall())

    conn.close()

    # Ensure all 3 types are represented
    sentiments = {
        'Positive': sentiment_data.get('Positive', 0),
        'Negative': sentiment_data.get('Negative', 0),
        'Neutral': sentiment_data.get('Neutral', 0)
    }

    return render_template('view_feedback.html', feedbacks=feedbacks, sentiments=sentiments)



@app.route('/logout')
def logout():
    session.clear()  # Clear all session data
    return redirect(url_for('home'))


@app.route('/thank_you')
def thank_you():
    return '''
    <h2>Thank you!</h2>
    <p>Your feedback has been submitted and emailed to the admin.</p>
    '''

import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename
from datetime import datetime

app.secret_key = 'your_secret'
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Admin: Add Equipment
@app.route('/admin/add_equipment', methods=['GET', 'POST'])
def add_equipment():
    if 'admin' not in session:
        return redirect('/admin_login')

    if request.method == 'POST':
        name = request.form['name']
        rent_price = request.form['rent_price']
        time_limit = request.form['time_limit']
        cultivate_type = request.form['cultivate_type']
        description = request.form['description']

        image = request.files['image']
        filename = secure_filename(image.filename)
        image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        conn = sqlite3.connect('agri.db')
        c = conn.cursor()
        c.execute("INSERT INTO equipment (name, rent_price, time_limit, cultivate_type, image, description) VALUES (?, ?, ?, ?, ?, ?)",
                  (name, rent_price, time_limit, cultivate_type, filename, description))
        conn.commit()
        conn.close()
        flash("Equipment added successfully")
        return redirect(url_for('add_equipment'))

    return render_template('admin_add_equipment.html')

# User: View and Rent Equipment
@app.route('/equipments')
def view_equipments():
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    c.execute("SELECT * FROM equipment")
    equipments = c.fetchall()
    conn.close()
    return render_template('view_equipments.html', equipments=equipments)

@app.route('/rent_equipment/<int:equipment_id>', methods=['GET', 'POST'])
def rent_equipment(equipment_id):
    if request.method == 'POST':
        user_name = request.form['user_name']
        user_contact = request.form['user_contact']
        rent_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = sqlite3.connect('agri.db')
        c = conn.cursor()
        c.execute("INSERT INTO equipment_rentals (user_name, user_contact, equipment_id, rent_date) VALUES (?, ?, ?, ?)",
                  (user_name, user_contact, equipment_id, rent_date))
        conn.commit()
        conn.close()
        flash("Rental request submitted successfully")
        return redirect(url_for('view_equipments'))

    return render_template('rent_form.html', equipment_id=equipment_id)

import subprocess
@app.route('/start_webcam')
def start_webcam():
    try:
        # Run live.py using subprocess
        subprocess.Popen(["python", "live.py"])
        return redirect(url_for('dashboard'))
    except Exception as e:
        return f"An error occurred: {str(e)}"
    

def get_accepted_orders():
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    query = '''
        SELECT orders.id, users.name, users.email, users.mobile, users.location,
               orders.product_id, orders.quantity, orders.total_price, orders.status
        FROM orders
        JOIN users ON orders.user_id = users.id
        WHERE orders.status = 'Accepted'
    '''
    c.execute(query)
    results = c.fetchall()
    conn.close()
    return results

@app.route('/accepted_orders')
def accepted_orders():
    orders = get_accepted_orders()
    return render_template('accepted_orders.html', orders=orders)

@app.route('/accept-order/<int:order_id>', methods=['POST'])
def accept_order(order_id):
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    c.execute('UPDATE orders SET status = ? WHERE id = ?', ('Accepted', order_id))
    conn.commit()
    conn.close()
    return redirect(url_for('accepted_orders'))

@app.route('/remove-order/<int:order_id>', methods=['POST'])
def remove_order(order_id):
    conn = sqlite3.connect('agri.db')
    c = conn.cursor()
    c.execute('DELETE FROM orders WHERE id = ?', (order_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('accepted_orders'))

# app.py - கோடின் ஓரத்தில் (No Indentation/0 space) இதை பேஸ்ட் செய்யவும்
import subprocess # <- இது கோடின் ஆரம்பத்தில் இருந்தால், மீண்டும் சேர்க்கத் தேவையில்லை

@app.route('/run_camera')
def run_camera():
    try:
        # live.py-ஐ இயக்க 
        subprocess.run(["python", "live.py"]) 
        # கேமரா முடிந்த பிறகு dashboard-க்கு திருப்பி அனுப்ப 
        return redirect(url_for('dashboard'))
    except Exception as e:
        # ஏதேனும் பிழை ஏற்பட்டால்
        return f"An error occurred: {str(e)}"



if __name__ == '__main__':
    init_db()
    app.run(debug=True)
