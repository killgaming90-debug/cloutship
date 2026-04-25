#!/usr/bin/env python3
"""
CloutShip - Shopify Dropshipping Platform
Complete working Flask app with Shopify integration
"""

import os
import json
import time
import secrets
import hashlib
import hmac
import pymysql
import pymysql.cursors
from werkzeug.middleware.proxy_fix import ProxyFix
import requests
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')


# Proxy fix for cPanel / Passenger
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

# App Configuration
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('SESSION_COOKIE_SECURE', 'False').lower() == 'true'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = 86400  # 1 day

# Upload Configuration (supporting absolute paths for cPanel)
UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', os.path.join(app.root_path, 'static', 'uploads', 'products'))

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Custom Template Filters
@app.template_filter('from_json')
def from_json(value):
    """Parse JSON string to Python object"""
    if not value:
        return []
    try:
        return json.loads(value)
    except:
        return []

# Shopify Configuration
SHOPIFY_API_KEY = "50a336989dcae4a7c315b048dadfb3ac"
SHOPIFY_API_SECRET = "shpss_d8cd14da1af60359dc8d31b788f68ec"
SHOPIFY_SCOPES = "read_products,write_products,read_orders,write_orders"
APP_URL = os.environ.get('APP_URL', 'http://localhost:5000')
DATABASE = os.environ.get('DATABASE', 'cloutship.db')

# Production Domain for Shopify Image URLs (set this in production)
# For local testing, will use request.host_url automatically
PRODUCTION_DOMAIN = os.environ.get('PRODUCTION_DOMAIN', '')

# ============================================================================
# DATABASE FUNCTIONS
# ============================================================================

def get_db():
    """Get database connection"""
    conn = pymysql.connect(
        host=os.environ.get('DB_HOST', 'localhost'),
        user=os.environ.get('DB_USER', ''),
        password=os.environ.get('DB_PASS', ''),
        database=os.environ.get('DB_NAME', ''),
        cursorclass=pymysql.cursors.DictCursor
    )
    return conn

def init_db():
    """Initialize database tables"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTO_INCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'creator',
            business_name TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Migration: Add business_name column if not exists (for existing databases)
    try:
        cursor.execute('SELECT business_name FROM users LIMIT 1')
    except:
        cursor.execute('ALTER TABLE users ADD COLUMN business_name TEXT')
        print("[DATABASE] Added business_name column to users table")
    
    # Products table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTO_INCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            vendor_id INTEGER,
            category TEXT,
            image_url TEXT,
            images TEXT,
            stock INTEGER DEFAULT 0,
            cost_price REAL DEFAULT 0,
            dd_code TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Migration: Add images column if not exists (for existing databases)
    try:
        cursor.execute('SELECT images FROM products LIMIT 1')
    except:
        cursor.execute('ALTER TABLE products ADD COLUMN images TEXT')
        print("[DATABASE] Added images column to products table")
    
    # Migration: Add cost_price column if not exists
    try:
        cursor.execute('SELECT cost_price FROM products LIMIT 1')
    except:
        cursor.execute('ALTER TABLE products ADD COLUMN cost_price REAL DEFAULT 0')
        print("[DATABASE] Added cost_price column to products table")
    
    # Migration: Add dd_code column if not exists (for existing databases)
    try:
        cursor.execute('SELECT dd_code FROM products LIMIT 1')
    except:
        cursor.execute('ALTER TABLE products ADD COLUMN dd_code TEXT')
        print("[DATABASE] Added dd_code column to products table")
    
    # Migration: Add vendor_id column if not exists (for existing databases)
    try:
        cursor.execute('SELECT vendor_id FROM products LIMIT 1')
    except:
        cursor.execute('ALTER TABLE products ADD COLUMN vendor_id INTEGER')
        print("[DATABASE] Added vendor_id column to products table")
    
    # Migration: Add status column if not exists (for existing databases)
    try:
        cursor.execute('SELECT status FROM products LIMIT 1')
    except:
        cursor.execute("ALTER TABLE products ADD COLUMN status TEXT DEFAULT 'active'")
        print("[DATABASE] Added status column to products table")
    
    # Migration: Add vendor_id to shopify_pushed_products if not exists
    try:
        cursor.execute('SELECT vendor_id FROM shopify_pushed_products LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_pushed_products ADD COLUMN vendor_id INTEGER')
        print("[DATABASE] Added vendor_id column to shopify_pushed_products table")
    
    # Migration: Add local_product_id to shopify_pushed_products if not exists
    try:
        cursor.execute('SELECT local_product_id FROM shopify_pushed_products LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_pushed_products ADD COLUMN local_product_id INTEGER')
        print("[DATABASE] Added local_product_id column to shopify_pushed_products table")
        
    # Migration: Add business_name column to users if not exists
    try:
        cursor.execute('SELECT business_name FROM users LIMIT 1')
    except:
        cursor.execute('ALTER TABLE users ADD COLUMN business_name TEXT')
        print("[DATABASE] Added business_name column to users table")
    
    # Orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTO_INCREMENT,
            vendor_id INTEGER,
            customer_name TEXT,
            customer_email TEXT,
            total_amount REAL,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Vendor wallet table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vendor_wallet (
            id INTEGER PRIMARY KEY AUTO_INCREMENT,
            vendor_id INTEGER NOT NULL,
            balance REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Shopify stores table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS shopify_stores (
            id INTEGER PRIMARY KEY AUTO_INCREMENT,
            creator_id INTEGER NOT NULL,
            shop_domain TEXT NOT NULL,
            access_token TEXT NOT NULL,
            shop_name TEXT,
            is_connected INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (creator_id) REFERENCES users(id)
        )
    ''')
    
    # Shopify orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS shopify_orders (
            id INTEGER PRIMARY KEY AUTO_INCREMENT,
            creator_id INTEGER NOT NULL,
            vendor_id INTEGER,
            shopify_order_id TEXT NOT NULL,
            order_number TEXT,
            customer_name TEXT,
            customer_email TEXT,
            total_price REAL,
            currency TEXT DEFAULT 'USD',
            product_id INTEGER,
            product_name TEXT,
            dd_code TEXT,
            status TEXT DEFAULT 'pending',
            fulfillment_status TEXT,
            line_items TEXT,
            order_data TEXT,
            created_at TIMESTAMP,
            synced_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Migration: Add dd_code column to shopify_orders if not exists
    try:
        cursor.execute('SELECT dd_code FROM shopify_orders LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_orders ADD COLUMN dd_code TEXT')
        print("[DATABASE] Added dd_code column to shopify_orders table")
    
    # Migration: Add vendor_id column to shopify_orders if not exists
    try:
        cursor.execute('SELECT vendor_id FROM shopify_orders LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_orders ADD COLUMN vendor_id INTEGER')
        print("[DATABASE] Added vendor_id column to shopify_orders table")
    
    # Migration: Add product_id column to shopify_orders if not exists
    try:
        cursor.execute('SELECT product_id FROM shopify_orders LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_orders ADD COLUMN product_id INTEGER')
        print("[DATABASE] Added product_id column to shopify_orders table")
    
    # Migration: Add product_name column to shopify_orders if not exists
    try:
        cursor.execute('SELECT product_name FROM shopify_orders LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_orders ADD COLUMN product_name TEXT')
        print("[DATABASE] Added product_name column to shopify_orders table")
    
    # Migration: Add status column to shopify_orders if not exists
    try:
        cursor.execute('SELECT status FROM shopify_orders LIMIT 1')
    except:
        cursor.execute("ALTER TABLE shopify_orders ADD COLUMN status TEXT DEFAULT 'pending'")
        print("[DATABASE] Added status column to shopify_orders table")
    
    # Migration: Add tracking_id to shopify_orders if not exists
    try:
        cursor.execute('SELECT tracking_id FROM shopify_orders LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_orders ADD COLUMN tracking_id TEXT')
        print("[DATABASE] Added tracking_id column to shopify_orders table")
    
    # Migration: Add courier_name to shopify_orders if not exists
    try:
        cursor.execute('SELECT courier_name FROM shopify_orders LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_orders ADD COLUMN courier_name TEXT')
        print("[DATABASE] Added courier_name column to shopify_orders table")
    
    # Migration: Add shipped_at to shopify_orders if not exists
    try:
        cursor.execute('SELECT shipped_at FROM shopify_orders LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_orders ADD COLUMN shipped_at TIMESTAMP')
        print("[DATABASE] Added shipped_at column to shopify_orders table")
    
    # Migration: Add delivered_at to shopify_orders if not exists
    try:
        cursor.execute('SELECT delivered_at FROM shopify_orders LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_orders ADD COLUMN delivered_at TIMESTAMP')
        print("[DATABASE] Added delivered_at column to shopify_orders table")
    
    # Migration: Add platform_price to shopify_orders if not exists
    try:
        cursor.execute('SELECT platform_price FROM shopify_orders LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_orders ADD COLUMN platform_price REAL')
        print("[DATABASE] Added platform_price column to shopify_orders table")
    
    # Migration: Add selling_price to shopify_orders if not exists
    try:
        cursor.execute('SELECT selling_price FROM shopify_orders LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_orders ADD COLUMN selling_price REAL')
        print("[DATABASE] Added selling_price column to shopify_orders table")
    
    # Migration: Add vendor_margin to shopify_orders if not exists
    try:
        cursor.execute('SELECT vendor_margin FROM shopify_orders LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_orders ADD COLUMN vendor_margin REAL')
        print("[DATABASE] Added vendor_margin column to shopify_orders table")
    
    # Order Timeline table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS order_timeline (
            id INTEGER PRIMARY KEY AUTO_INCREMENT,
            order_id INTEGER NOT NULL,
            status TEXT,
            message TEXT,
            created_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (order_id) REFERENCES shopify_orders(id)
        )
    ''')
    
    # Shopify pushed products table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS shopify_pushed_products (
            id INTEGER PRIMARY KEY AUTO_INCREMENT,
            creator_id INTEGER NOT NULL,
            vendor_id INTEGER,
            local_product_id INTEGER,
            product_title TEXT NOT NULL,
            product_price REAL,
            product_description TEXT,
            shopify_product_id TEXT,
            dd_code TEXT,
            pushed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Migration: Add dd_code to shopify_pushed_products if not exists
    try:
        cursor.execute('SELECT dd_code FROM shopify_pushed_products LIMIT 1')
    except:
        cursor.execute('ALTER TABLE shopify_pushed_products ADD COLUMN dd_code TEXT')
        print("[DATABASE] Added dd_code column to shopify_pushed_products table")
    
    conn.commit()
    conn.close()
    print("[DATABASE] Tables initialized successfully")

# ============================================================================
# DECORATORS
# ============================================================================

def login_required(f):
    """Require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(roles):
    """Require specific role"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if session.get('role') not in roles:
                flash('Access denied', 'error')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# ============================================================================
# ROUTES
# ============================================================================

@app.route('/')
def index():
    """Home page"""
    if 'user_id' in session:
        if session.get('role') == 'creator':
            return redirect(url_for('dashboard'))
        elif session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Debug print
        print(f"[LOGIN DEBUG] Email: {email}, Password entered: {password}")
        
        # Hash the password for comparison
        import hashlib
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        print(f"[LOGIN DEBUG] Hashed password: {hashed_password}")
        
        conn = get_db()
        cursor = conn.cursor()
        
        # First check if user exists and see stored password
        cursor.execute('SELECT * FROM users WHERE email = %s', (email,))
        user = cursor.fetchone()
        
        if user:
            stored_password = user['password']
            print(f"[LOGIN DEBUG] Stored password: {stored_password}")
            print(f"[LOGIN DEBUG] Password match: {stored_password == hashed_password}")
            
            # Try with hashed password
            if stored_password == hashed_password:
                print(f"[LOGIN DEBUG] HASH MATCH - Logging in user")
                session['user_id'] = user['id']
                session['user_name'] = user['name']
                session['role'] = user['role']
                conn.close()
                flash('Login successful!', 'success')
                
                if user['role'] == 'creator':
                    return redirect(url_for('creator_marketplace'))
                elif user['role'] == 'vendor':
                    return redirect(url_for('vendor_dashboard'))
                else:
                    return redirect(url_for('admin_dashboard'))
            else:
                # Try with plain text for backward compatibility
                print(f"[LOGIN DEBUG] Hash didn't match, trying plain text...")
                if stored_password == password:
                    print(f"[LOGIN DEBUG] PLAIN TEXT MATCH - Upgrading password")
                    # Update to hashed password
                    cursor.execute('UPDATE users SET password = %s WHERE email = %s', (hashed_password, email))
                    conn.commit()
                    
                    session['user_id'] = user['id']
                    session['user_name'] = user['name']
                    session['role'] = user['role']
                    conn.close()
                    flash('Login successful! Password upgraded to secure format.', 'success')
                    
                    if user['role'] == 'creator':
                        return redirect(url_for('creator_marketplace'))
                    elif user['role'] == 'vendor':
                        return redirect(url_for('vendor_dashboard'))
                    else:
                        return redirect(url_for('admin_dashboard'))
                else:
                    print(f"[LOGIN DEBUG] Both hash and plain text failed")
        else:
            print(f"[LOGIN DEBUG] User not found with email: {email}")
        
        conn.close()
        flash('Invalid email or password', 'danger')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Signup page"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        
        # Debug print
        print(f"[SIGNUP] ========== SIGNUP START ==========")
        print(f"[SIGNUP] Email: {email}")
        print(f"[SIGNUP] Raw password: {password}")
        print(f"[SIGNUP] Password length: {len(password)}")
        
        # Hash the password before saving
        import hashlib
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        print(f"[SIGNUP] Hashed password: {hashed_password}")
        print(f"[SIGNUP] Hash length: {len(hashed_password)}")
        
        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute('''
                INSERT INTO users (name, email, password, role)
                VALUES (%s, %s, %s, 'creator')
            ''', (name, email, hashed_password))
            conn.commit()
            print(f"[SIGNUP DEBUG] User created successfully with hashed password")
            flash('Account created! Please login.', 'success')
            return redirect(url_for('login'))
        except pymysql.err.IntegrityError:
            flash('Email already exists', 'error')
        finally:
            conn.close()
    
    return render_template('signup.html')

@app.route('/logout')
def logout():
    """Logout"""
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('login'))

@app.route('/creator/dashboard')
@login_required
def creator_dashboard():
    """Creator dashboard - redirects to /creator (marketplace)"""
    return redirect(url_for('creator_marketplace'))

# Alias for dashboard route
@app.route('/dashboard')
@login_required
def dashboard():
    if session.get('role') == 'creator':
        return redirect(url_for('creator_marketplace'))
    elif session.get('role') == 'vendor':
        return redirect(url_for('vendor_dashboard'))
    else:
        return redirect(url_for('admin_dashboard'))

@app.route('/vendor/dashboard')
@login_required
@role_required(['vendor'])
def vendor_dashboard():
    """Vendor dashboard with stats"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Get vendor stats
    try:
        cursor.execute('''
            SELECT 
                COALESCE(COUNT(*), 0) as total_orders,
                COALESCE(SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END), 0) as pending_orders,
                COALESCE(SUM(CASE WHEN status = 'processing' THEN 1 ELSE 0 END), 0) as processing_orders,
                COALESCE(SUM(CASE WHEN status = 'shipped' THEN 1 ELSE 0 END), 0) as shipped_orders,
                COALESCE(SUM(total_price), 0) as total_revenue
            FROM shopify_orders WHERE vendor_id = %s
        ''', (session['user_id'],))
        stats = cursor.fetchone()
        stats = dict(stats)
    except:
        stats = {'total_orders': 0, 'pending_orders': 0, 'processing_orders': 0, 'shipped_orders': 0, 'total_revenue': 0}
    
    conn.close()
    return render_template('vendor/dashboard.html', stats=stats)

@app.route('/vendor/products')
@login_required
@role_required(['vendor'])
def vendor_products():
    """Vendor products list"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM products WHERE vendor_id = %s ORDER BY created_at DESC
    ''', (session['user_id'],))
    products = cursor.fetchall()
    conn.close()
    return render_template('vendor/products.html', products=products)

@app.route('/vendor/add-product', methods=['GET', 'POST'])
@login_required
@role_required(['vendor'])
def vendor_add_product():
    """Add new product"""
    if request.method == 'POST':
        print("[ADD PRODUCT] ========== FORM SUBMITTED ==========")
        try:
            # Debug: Print all form data
            print(f"[ADD PRODUCT] Form data: {dict(request.form)}")
            print(f"[ADD PRODUCT] Files: {request.files}")
            
            name = request.form.get('name', '').strip()
            description = request.form.get('description', '').strip()
            category = request.form.get('category', '').strip()
            price_raw = request.form.get('price', '0')
            cost_price_raw = request.form.get('cost_price', '0')
            stock_raw = request.form.get('stock', '0')
            
            print(f"[ADD PRODUCT] name={name}, category={category}")
            print(f"[ADD PRODUCT] price_raw={price_raw}, cost_price_raw={cost_price_raw}, stock_raw={stock_raw}")
            
            # Validate required fields
            if not name:
                flash('Product name is required!', 'danger')
                return redirect(url_for('vendor_add_product'))
            if not category:
                flash('Category is required!', 'danger')
                return redirect(url_for('vendor_add_product'))
            
            # Convert to numbers safely
            try:
                price = float(price_raw) if price_raw else 0.0
                cost_price = float(cost_price_raw) if cost_price_raw else 0.0
                stock = int(stock_raw) if stock_raw else 0
            except ValueError as e:
                print(f"[ADD PRODUCT] Number conversion error: {e}")
                flash(f'Invalid number format: {e}', 'danger')
                return redirect(url_for('vendor_add_product'))
            
            print(f"[ADD PRODUCT] Converted: price={price}, cost_price={cost_price}, stock={stock}")
            
            # Handle image uploads
            image_urls = []
            if 'images' in request.files:
                files = request.files.getlist('images')
                print(f"[ADD PRODUCT] {len(files)} file(s) uploaded")
                
                # Ensure upload directory exists
                upload_dir = os.path.join('static', 'uploads', 'products')
                os.makedirs(upload_dir, exist_ok=True)
                print(f"[ADD PRODUCT] Upload dir: {upload_dir}")
                
                for i, file in enumerate(files):
                    if file and file.filename:
                        # Secure filename and save
                        filename = secure_filename(file.filename)
                        timestamp = int(time.time())
                        unique_filename = f"{timestamp}_{filename}"
                        filepath = os.path.join(upload_dir, unique_filename)
                        file.save(filepath)
                        image_urls.append(unique_filename)  # Save just filename, not full path
                        print(f"[ADD PRODUCT] Saved file {i+1}: {unique_filename}")
            
            print(f"[ADD PRODUCT] Total images: {len(image_urls)}")
            
            # Save product to database
            print(f"[ADD PRODUCT] Saving to database...")
            conn = get_db()
            cursor = conn.cursor()
            
            # Debug: Check table schema
            cursor.execute("SHOW COLUMNS FROM products")
            columns = cursor.fetchall()
            print(f"[ADD PRODUCT] Products table columns: {[c[1] for c in columns]}")
            
            cursor.execute('''
                INSERT INTO products (name, description, category, price, cost_price, stock, images, vendor_id, status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'pending', CURRENT_TIMESTAMP)
            ''', (name, description, category, price, cost_price, stock, json.dumps(image_urls), session['user_id']))
            conn.commit()
            product_id = cursor.lastrowid
            conn.close()
            
            print(f"[ADD PRODUCT] SUCCESS! Product ID: {product_id}")
            flash('Product submitted for approval! Waiting for admin review.', 'success')
            return redirect(url_for('vendor_products'))
            
        except Exception as e:
            import traceback
            print(f"[ADD PRODUCT] ERROR: {str(e)}")
            print(f"[ADD PRODUCT] TRACEBACK: {traceback.format_exc()}")
            flash(f'Error adding product: {str(e)}', 'danger')
            return redirect(url_for('vendor_add_product'))
    
    return render_template('vendor/add_product.html')

@app.route('/vendor/orders')
@login_required
@role_required(['vendor'])
def vendor_orders():
    """Vendor orders page"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT o.*, p.name as product_name 
        FROM shopify_orders o
        LEFT JOIN products p ON o.product_id = p.id
        WHERE o.vendor_id = %s 
        ORDER BY o.created_at DESC
    ''', (session['user_id'],))
    orders = cursor.fetchall()
    conn.close()
    return render_template('vendor/orders.html', orders=orders)

@app.route('/vendor/shipment')
@login_required
@role_required(['vendor'])
def vendor_shipment():
    """Vendor shipment page"""
    return render_template('vendor/shipment.html')

@app.route('/vendor/inventory')
@login_required
@role_required(['vendor'])
def vendor_inventory():
    """Vendor inventory page"""
    return render_template('vendor/inventory.html')

@app.route('/vendor/returns')
@login_required
@role_required(['vendor'])
def vendor_returns():
    """Vendor returns page"""
    return render_template('vendor/returns.html')

@app.route('/vendor/payments')
@login_required
@role_required(['vendor'])
def vendor_payments():
    """Vendor payments page"""
    return render_template('vendor/payments.html')

@app.route('/vendor/analytics')
@login_required
@role_required(['vendor'])
def vendor_analytics():
    """Vendor analytics page"""
    return render_template('vendor/analytics.html')

@app.route('/vendor/settings')
@login_required
@role_required(['vendor'])
def vendor_settings():
    """Vendor settings page"""
    return render_template('vendor/settings.html')

@app.route('/admin/dashboard')
@login_required
@role_required(['admin'])
def admin_dashboard():
    """Admin dashboard with stats"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Get admin stats
    try:
        cursor.execute('''
            SELECT 
                (SELECT COUNT(*) FROM users WHERE role = 'creator') as total_creators,
                (SELECT COUNT(*) FROM users WHERE role = 'vendor') as total_vendors,
                (SELECT COUNT(*) FROM shopify_orders) as total_orders,
                (SELECT COUNT(*) FROM products WHERE status = 'pending' OR status IS NULL) as pending_approvals,
                COALESCE((SELECT SUM(total_price) FROM shopify_orders), 0) as total_revenue
        ''')
        stats = cursor.fetchone()
        # Add total_users as sum of creators and vendors
        stats = dict(stats)
        stats['total_users'] = stats.get('total_creators', 0) + stats.get('total_vendors', 0)
    except:
        stats = {'total_creators': 0, 'total_vendors': 0, 'total_orders': 0, 'pending_approvals': 0, 'total_revenue': 0, 'total_users': 0}
    
    conn.close()
    return render_template('admin/dashboard.html', stats=stats)

@app.route('/admin/products')
@login_required
@role_required(['admin'])
def admin_products():
    """Admin products management page"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Get all products with vendor names
    cursor.execute('''
        SELECT p.*, u.name as vendor_name
        FROM products p
        LEFT JOIN users u ON p.vendor_id = u.id
        ORDER BY p.created_at DESC
    ''')
    products = cursor.fetchall()
    
    # Get stats
    try:
        cursor.execute('''
            SELECT 
                COALESCE(COUNT(*), 0) as total,
                COALESCE(SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END), 0) as pending,
                COALESCE(SUM(CASE WHEN status = 'approved' THEN 1 ELSE 0 END), 0) as approved
            FROM products
        ''')
        stats = cursor.fetchone()
        stats = dict(stats)
    except:
        stats = {'total': 0, 'pending': 0, 'approved': 0}
    
    # Get pending approvals count for sidebar badge
    pending_approvals = stats.get('pending', 0)
    
    # Get pending count for template filters
    pending_count = stats.get('pending', 0)
    
    # Get unread notifications count (placeholder for future notification system)
    unread_notifications = 0
    
    conn.close()
    return render_template('admin/products.html', products=products, stats=stats, pending_approvals=pending_approvals, pending_count=pending_count, unread_notifications=unread_notifications)

# ============================================================================
# CREATOR DASHBOARD ROUTES (14 Menu Items)
# ============================================================================

@app.route('/creator/analytics')
@login_required
def creator_analytics():
    """Analytics page"""
    return render_template('creator/analytics.html')

@app.route('/creator/orders')
@login_required
def creator_orders():
    """Orders page with filter tabs - merged Shopify and regular orders"""
    conn = get_db()
    cursor = conn.cursor()
    user_id = session['user_id']
    
    # Get status filter from query param
    status_filter = request.args.get('status', 'all')
    
    # ====== GET SHOPIFY ORDERS (as primary orders for creators) ======
    # Handle missing status column gracefully
    try:
        if status_filter == 'all':
            cursor.execute('''
                SELECT *, 'shopify' as order_source 
                FROM shopify_orders 
                WHERE creator_id = %s 
                ORDER BY created_at DESC
            ''', (user_id,))
        else:
            cursor.execute('''
                SELECT *, 'shopify' as order_source 
                FROM shopify_orders 
                WHERE creator_id = %s AND status = %s
                ORDER BY created_at DESC
            ''', (user_id, status_filter))
        shopify_orders = cursor.fetchall()
    except:
        # Fallback: get orders without status filter
        cursor.execute('''
            SELECT *, 'shopify' as order_source 
            FROM shopify_orders 
            WHERE creator_id = %s 
            ORDER BY created_at DESC
        ''', (user_id,))
        shopify_orders = cursor.fetchall()
    
    # ====== GET REGULAR ORDERS (for vendor view) ======
    cursor.execute('''
        SELECT *, 'internal' as order_source 
        FROM orders 
        WHERE vendor_id = %s 
        ORDER BY created_at DESC
    ''', (user_id,))
    internal_orders = cursor.fetchall()
    
    # Merge orders - Shopify orders as primary
    all_orders = list(shopify_orders) + list(internal_orders)
    
    # Get status counts from Shopify orders - handle missing column
    try:
        cursor.execute('''
            SELECT status, COUNT(*) as count 
            FROM shopify_orders 
            WHERE creator_id = %s 
            GROUP BY status
        ''', (user_id,))
        status_counts = cursor.fetchall()
    except:
        status_counts = []
    
    # Build status counts map
    status_counts_map = {}
    for row in status_counts:
        status_counts_map[row['status']] = row['count']
    
    # Ensure all statuses are represented
    for status in ['pending', 'processing', 'shipped', 'delivered', 'cancelled']:
        if status not in status_counts_map:
            status_counts_map[status] = 0
    
    conn.close()
    return render_template('creator/orders.html', 
                         orders=all_orders,
                         shopify_orders=shopify_orders,
                         internal_orders=internal_orders,
                         status_filter=status_filter,
                         status_counts=status_counts,
                         status_counts_map=status_counts_map,
                         total_orders=len(all_orders))

@app.route('/creator/shipment')
@login_required
def creator_shipment():
    """Shipment tracking page"""
    return render_template('creator/shipment.html')

@app.route('/creator/products')
@login_required
def creator_products():
    """My Products page - products added by creator"""
    conn = get_db()
    cursor = conn.cursor()
    user_id = session['user_id']
    
    cursor.execute('''
        SELECT * FROM products 
        WHERE vendor_id = %s 
        ORDER BY created_at DESC
    ''', (user_id,))
    products = cursor.fetchall()
    
    # Get stats
    cursor.execute('SELECT COUNT(*) FROM products WHERE vendor_id = %s', (user_id,))
    total_products = cursor.fetchone()[0]
    
    try:
        cursor.execute('SELECT COUNT(*) FROM products WHERE vendor_id = %s AND status = %s', (user_id, 'active'))
        live_products = cursor.fetchone()[0]
    except:
        live_products = cursor.fetchone()[0] if cursor.execute('SELECT COUNT(*) FROM products WHERE vendor_id = %s', (user_id,)) else 0
    
    try:
        cursor.execute('SELECT COUNT(*) FROM products WHERE vendor_id = %s AND status = %s', (user_id, 'draft'))
        draft_products = cursor.fetchone()[0]
    except:
        draft_products = 0
    
    conn.close()
    return render_template('creator/products.html', 
                         products=products,
                         total_products=total_products,
                         live_products=live_products,
                         draft_products=draft_products)

@app.route('/creator')
@login_required
def creator_marketplace():
    """Product marketplace - browse all products with real stats"""
    conn = get_db()
    cursor = conn.cursor()
    user_id = session['user_id']
    
    # ====== REAL DASHBOARD STATS ======
    # Total orders for this creator
    cursor.execute('''
        SELECT COUNT(*) as total FROM shopify_orders 
        WHERE creator_id = %s
    ''', (user_id,))
    total_orders = cursor.fetchone()['total'] or 0
    
    # Today's orders
    cursor.execute('''
        SELECT COUNT(*) as today FROM shopify_orders 
        WHERE creator_id = %s AND date(created_at) = CURDATE()
    ''', (user_id,))
    today_orders = cursor.fetchone()['today'] or 0
    
    # Total revenue - handle missing status column
    try:
        cursor.execute('''
            SELECT COALESCE(SUM(total_price), 0) as revenue 
            FROM shopify_orders 
            WHERE creator_id = %s AND status != 'cancelled'
        ''', (user_id,))
        total_revenue = cursor.fetchone()['revenue'] or 0
    except:
        cursor.execute('''
            SELECT COALESCE(SUM(total_price), 0) as revenue 
            FROM shopify_orders 
            WHERE creator_id = %s
        ''', (user_id,))
        total_revenue = cursor.fetchone()['revenue'] or 0
    
    # Wallet balance (get from vendor_wallet or users table)
    cursor.execute('SELECT COALESCE(balance, 0) as balance FROM vendor_wallet WHERE vendor_id = %s', (user_id,))
    wallet_row = cursor.fetchone()
    wallet_balance = wallet_row['balance'] if wallet_row else 0
    
    # Products pushed to Shopify
    cursor.execute('''
        SELECT COUNT(*) as pushed FROM shopify_pushed_products 
        WHERE creator_id = %s
    ''', (user_id,))
    products_pushed = cursor.fetchone()['pushed'] or 0
    
    # Active products (approved) - handle missing status column
    try:
        cursor.execute('''
            SELECT COUNT(*) as active FROM products 
            WHERE status = 'active'
        ''', ())
        active_products = cursor.fetchone()['active'] or 0
    except:
        cursor.execute('SELECT COUNT(*) as active FROM products')
        active_products = cursor.fetchone()['active'] or 0
    
    # Conversion rate (calculated)
    conversion_rate = 2.5  # Default, can calculate from visits/orders
    
    # Store stats in session for display
    dashboard_stats = {
        'total_orders': total_orders,
        'today_orders': today_orders,
        'total_revenue': total_revenue,
        'wallet_balance': wallet_balance,
        'products_pushed': products_pushed,
        'active_products': active_products,
        'conversion_rate': conversion_rate,
        'today_revenue': total_revenue * 0.1  # Approx 10% of total as today's
    }
    
    # ====== PRODUCTS DATA ======
    # Get all active products - handle missing status column
    try:
        cursor.execute('SELECT * FROM products WHERE status = %s ORDER BY created_at DESC', ('active',))
        all_products = cursor.fetchall()
    except:
        cursor.execute('SELECT * FROM products ORDER BY created_at DESC')
        all_products = cursor.fetchall()
    
    # Convert to list for slicing
    products_list = list(all_products)
    
    # Split into categories for template
    extreme_products = products_list[:4] if len(products_list) >= 4 else products_list
    hot_products = products_list[2:6] if len(products_list) >= 6 else products_list
    new_products = products_list[:8] if len(products_list) >= 8 else products_list
    
    # Get user-specific products (for "my products" section)
    cursor.execute('SELECT * FROM products WHERE vendor_id = %s ORDER BY created_at DESC', (user_id,))
    my_products = cursor.fetchall()
    
    # Split products by category for different sections
    gardening_products = [p for p in products_list if p['category'] == 'Gardening']
    electronics_products = [p for p in products_list if p['category'] == 'Electronics']
    sports_products = [p for p in products_list if p['category'] == 'Sports']
    beauty_products = [p for p in products_list if p['category'] == 'Beauty']
    
    conn.close()
    return render_template('creator/index.html', 
                         products=all_products,
                         extreme_products=extreme_products,
                         hot_products=hot_products,
                         new_products=new_products,
                         my_products=my_products,
                         gardening_products=gardening_products,
                         electronics_products=electronics_products,
                         sports_products=sports_products,
                         beauty_products=beauty_products,
                         all_approved_products=products_list,
                         stats=dashboard_stats)

@app.route('/product/<int:product_id>')
@login_required
def product_detail(product_id):
    """Product detail page"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM products WHERE id = %s', (product_id,))
    product = cursor.fetchone()
    conn.close()
    
    if not product:
        flash('Product not found', 'error')
        return redirect(url_for('creator_marketplace'))
    
    # Add mock data for display
    product_dict = dict(product)
    product_dict['rating'] = 4.5
    product_dict['inventory'] = product_dict.get('stock', 50)
    product_dict['supplier_score'] = 4.5
    product_dict['weight'] = 500
    product_dict['dd'] = 'DD 8917'
    product_dict['dimensions'] = '20x15x10 cm'
    product_dict['shipping_time'] = '3-5 days'
    
    return render_template('creator/product_details.html', product=product_dict)

@app.route('/creator/external_orders')
@login_required
def creator_external_orders():
    """External orders page"""
    return render_template('creator/external_orders.html')

@app.route('/creator/external_shipment')
@login_required
def creator_external_shipment():
    """External shipment page"""
    return render_template('creator/external_shipment.html')

@app.route('/creator/manage_product')
@login_required
def creator_manage_product():
    """Manage product page"""
    return render_template('creator/manage_product.html')

@app.route('/creator/source_product')
@login_required
def creator_source_product():
    """Source a product page"""
    return render_template('creator/source_product.html')

@app.route('/creator/rto')
@login_required
def creator_rto():
    """RTO Intelligence page"""
    return render_template('creator/rto.html')

@app.route('/creator/ndr')
@login_required
def creator_ndr():
    """NDR page"""
    return render_template('creator/ndr.html')

@app.route('/creator/billing')
@login_required
def creator_billing():
    """Billing/Wallet page"""
    conn = get_db()
    cursor = conn.cursor()
    user_id = session['user_id']
    
    cursor.execute('SELECT * FROM vendor_wallet WHERE vendor_id = %s', (user_id,))
    wallet = cursor.fetchone()
    
    if not wallet:
        cursor.execute('INSERT INTO vendor_wallet (vendor_id, balance) VALUES (%s, %s)', (user_id, 0.0))
        conn.commit()
        balance = 0.0
    else:
        balance = wallet['balance']
    
    # Mock stats for billing template
    stats = {
        'total_billed': balance + 5000,
        'paid': balance,
        'pending': 5000,
        'paid_count': 12,
        'pending_count': 3
    }
    
    conn.close()
    return render_template('creator/billing.html', wallet={'balance': balance}, balance=balance, stats=stats)

@app.route('/creator/wallet')
@login_required
def creator_wallet():
    """Wallet page alias"""
    conn = get_db()
    cursor = conn.cursor()
    user_id = session['user_id']
    
    cursor.execute('SELECT balance FROM vendor_wallet WHERE vendor_id = %s', (user_id,))
    wallet = cursor.fetchone()
    balance = wallet['balance'] if wallet else 0.0
    
    conn.close()
    return render_template('creator/wallet.html', balance=balance)

@app.route('/creator/channels')
@login_required
def creator_channels():
    """Channels page"""
    return render_template('creator/channels.html')

@app.route('/creator/settings')
@login_required
def creator_settings():
    """Settings page"""
    return render_template('creator/settings.html')

# ============================================================================
# SHOPIFY ROUTES
# ============================================================================

@app.route('/creator/shopify')
@login_required
@role_required(['creator'])
def shopify_settings():
    """Shopify settings page"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Get connected store
    cursor.execute('SELECT * FROM shopify_stores WHERE creator_id = %s', (session['user_id'],))
    store = cursor.fetchone()
    
    # Get recent orders
    orders = []
    if store:
        cursor.execute('''
            SELECT * FROM shopify_orders 
            WHERE creator_id = %s 
            ORDER BY created_at DESC LIMIT 20
        ''', (session['user_id'],))
        orders = cursor.fetchall()
    
    # Get pushed products
    cursor.execute('''
        SELECT * FROM shopify_pushed_products 
        WHERE creator_id = %s 
        ORDER BY pushed_at DESC LIMIT 10
    ''', (session['user_id'],))
    pushed_products = cursor.fetchall()
    
    conn.close()
    
    return render_template('creator/shopify_settings.html',
                        store=store,
                        orders=orders,
                        pushed_products=pushed_products)

def register_shopify_webhooks(shop_domain, access_token, creator_id):
    """Register webhooks for automatic order sync"""
    try:
        # Determine webhook URL
        webhook_url = os.environ.get('WEBHOOK_URL', 'https://yourdomain.com/webhook/shopify/order')
        
        # For local development, use ngrok or similar
        if 'localhost' in webhook_url or '127.0.0.1' in webhook_url:
            print(f"[WEBHOOK] Skipping webhook registration for local URL: {webhook_url}")
            return
        
        # Register orders/create webhook
        webhook_data = {
            'webhook': {
                'topic': 'orders/create',
                'address': webhook_url,
                'format': 'json'
            }
        }
        
        response = requests.post(
            f"https://{shop_domain}/admin/api/2024-01/webhooks.json",
            json=webhook_data,
            headers={
                'X-Shopify-Access-Token': access_token,
                'Content-Type': 'application/json'
            }
        )
        
        if response.status_code in [201, 422]:  # 422 means webhook already exists
            print(f"[WEBHOOK] Successfully registered orders/create webhook for {shop_domain}")
        else:
            print(f"[WEBHOOK] Failed to register webhook: {response.text}")
            
        # Also register orders/paid webhook for paid orders
        webhook_data_paid = {
            'webhook': {
                'topic': 'orders/paid',
                'address': webhook_url,
                'format': 'json'
            }
        }
        
        response_paid = requests.post(
            f"https://{shop_domain}/admin/api/2024-01/webhooks.json",
            json=webhook_data_paid,
            headers={
                'X-Shopify-Access-Token': access_token,
                'Content-Type': 'application/json'
            }
        )
        
        if response_paid.status_code in [201, 422]:
            print(f"[WEBHOOK] Successfully registered orders/paid webhook for {shop_domain}")
            
    except Exception as e:
        print(f"[WEBHOOK] Error registering webhooks: {str(e)}")


# Custom App Method - Direct connection with access token
@app.route('/creator/shopify/connect', methods=['POST'])
@login_required
@role_required(['creator'])
def shopify_connect():
    """Connect Shopify store using Custom App (Admin API access token)"""
    shop_domain = request.form.get('shop_domain', '').strip().lower()
    access_token = request.form.get('access_token', '').strip()
    
    if not shop_domain or not access_token:
        flash('Store domain and access token are required', 'error')
        return redirect(url_for('shopify_settings'))
    
    # Ensure domain format
    if not shop_domain.endswith('.myshopify.com'):
        shop_domain = shop_domain + '.myshopify.com'
    
    # Validate token format
    if not access_token.startswith('shpat_'):
        flash('Invalid access token format. It should start with "shpat_"', 'error')
        return redirect(url_for('shopify_settings'))
    
    try:
        # Test the connection by fetching shop info
        response = requests.get(
            f"https://{shop_domain}/admin/api/2024-01/shop.json",
            headers={'X-Shopify-Access-Token': access_token}
        )
        
        if response.status_code != 200:
            flash(f'Failed to connect: {response.json().get("errors", "Invalid credentials")}', 'error')
            return redirect(url_for('shopify_settings'))
        
        shop_data = response.json().get('shop', {})
        shop_name = shop_data.get('name', shop_domain)
        
        # Save to database
        conn = get_db()
        cursor = conn.cursor()
        
        # Remove old connection
        cursor.execute('DELETE FROM shopify_stores WHERE creator_id = %s', (session['user_id'],))
        
        # Insert new connection
        cursor.execute('''
            INSERT INTO shopify_stores (creator_id, shop_domain, access_token, shop_name, is_connected)
            VALUES (%s, %s, %s, %s, 1)
        ''', (session['user_id'], shop_domain, access_token, shop_name))
        
        conn.commit()
        conn.close()
        
        # Register webhooks for automatic order sync
        register_shopify_webhooks(shop_domain, access_token, session['user_id'])
        
        flash(f'Successfully connected to {shop_name}! Webhook registered for automatic order sync.', 'success')
        
    except Exception as e:
        flash(f'Connection error: {str(e)}', 'error')
    
    return redirect(url_for('shopify_settings'))

# API endpoint to get orders
@app.route('/creator/shopify/orders')
@login_required
@role_required(['creator'])
def get_shopify_orders():
    """Get synced orders for the connected store"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM shopify_orders 
        WHERE creator_id = %s 
        ORDER BY created_at DESC 
        LIMIT 20
    ''', (session['user_id'],))
    
    orders = cursor.fetchall()
    conn.close()
    
    # Convert to list of dicts
    orders_list = [dict(order) for order in orders]
    
    return jsonify({'success': True, 'orders': orders_list})

@app.route('/creator/shopify/push-product', methods=['POST'])
@login_required
@role_required(['creator'])
def push_product():
    """Push product to Shopify"""
    data = request.get_json()
    local_product_id = data.get('local_product_id')
    title = data.get('title', '').strip()
    platform_price = float(data.get('platform_price', 0) or 0)  # Original cost price
    selling_price = data.get('selling_price', data.get('price', '0'))  # Creator's selling price
    compare_price = data.get('compare_price', '')
    description = data.get('description', '')
    category = data.get('category', '')
    image_url = data.get('image_url', '')
    sku = data.get('sku', '')
    stock = data.get('stock', '100')
    dd_code = data.get('dd_code', '')
    skip_images = data.get('skip_images', False)  # Option to skip images for testing
    
    if not title:
        return jsonify({'error': 'Product title required'}), 400
    
    try:
        selling_price = float(selling_price)
        if compare_price:
            compare_price = float(compare_price)
    except ValueError:
        return jsonify({'error': 'Invalid price'}), 400
    
    # Calculate margin
    margin = selling_price - platform_price if platform_price else 0
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM shopify_stores WHERE creator_id = %s AND is_connected = 1', (session['user_id'],))
    store = cursor.fetchone()
    
    if not store:
        conn.close()
        return jsonify({'error': 'No Shopify store connected. Please connect your store first.'}), 400
    
    shop_domain = store['shop_domain']
    access_token = store['access_token']
    
    # Build complete variant data for checkout compatibility
    variant = {
        'title': 'Default Title',  # ← YEH ADD KIYA (Required for variant)
        'price': str(float(selling_price)),  # Ensure price is string and valid number
        'sku': sku or f"CS-{int(time.time())}",
        'inventory_quantity': int(stock) if stock else 100,
        'inventory_management': 'shopify',
        'inventory_policy': 'deny',  # Prevent overselling
        'requires_shipping': True,   # Required for checkout
        'taxable': True,           # Required for checkout
        'fulfillment_service': 'manual',
        'weight': 0.5,             # Required weight for shipping
        'weight_unit': 'kg',
        'option1': 'Default Title'  # Required for single variant products
    }
    
    # Add compare at price if provided and valid
    if compare_price and float(compare_price) > float(selling_price):
        variant['compare_at_price'] = str(float(compare_price))
    
    # Clean title - remove special characters that might cause issues
    import re
    clean_title = re.sub(r'[<>&"]', '', title).strip()
    full_title = f"{clean_title} | {dd_code}" if dd_code else clean_title
    
    # Build product data with all required fields
    product_data = {
        'product': {
            'title': full_title,
            'body_html': description or '',
            'product_type': category or 'General',
            'vendor': 'CloutShip',
            'variants': [variant],
            'status': 'active',
            'published': True,           # Publish to storefront
            'published_scope': 'global',  # Available on online store
            'tags': ['cloutship', 'dropshipping'] + ([dd_code] if dd_code else [])
        }
    }
    
    # Add image if provided - convert relative URL to absolute URL
    if image_url and not skip_images:
        # Convert relative URL to absolute URL for Shopify
        if image_url.startswith('/'):
            # Use production domain if set, otherwise use current request domain
            if PRODUCTION_DOMAIN:
                base_url = PRODUCTION_DOMAIN.rstrip('/')
            else:
                base_url = request.host_url.rstrip('/')
            image_url = f"{base_url}{image_url}"
        product_data['product']['images'] = [{'src': image_url}]
    
    try:
        response = requests.post(
            f"https://{shop_domain}/admin/api/2024-01/products.json",
            json=product_data,
            headers={
                'X-Shopify-Access-Token': access_token,
                'Content-Type': 'application/json'
            }
        )
        
        if response.status_code == 201:
            product = response.json().get('product', {})
            product_id = product.get('id')
            
            # Get vendor_id from local product if available
            vendor_id = None
            local_product_id = data.get('local_product_id')
            if local_product_id:
                cursor.execute('SELECT vendor_id FROM products WHERE id = %s', (local_product_id,))
                prod = cursor.fetchone()
                if prod:
                    vendor_id = prod['vendor_id'] if prod['vendor_id'] else None
            
            cursor.execute('''
                INSERT INTO shopify_pushed_products 
                (creator_id, vendor_id, local_product_id, product_title, product_price, product_description, shopify_product_id, dd_code)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ''', (session['user_id'], vendor_id, local_product_id, full_title, selling_price, description, str(product_id), dd_code))
            conn.commit()
            conn.close()
            
            return jsonify({
                'success': True,
                'message': f'Product "{title}" pushed successfully!',
                'shopify_product_id': product_id
            })
        else:
            error_msg = response.json().get('errors', str(response.text))
            conn.close()
            return jsonify({'error': f'Shopify error: {error_msg}'}), 400
            
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 500

@app.route('/creator/shopify/sync-orders', methods=['POST'])
@login_required
@role_required(['creator'])
def sync_orders():
    """Sync orders from Shopify"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM shopify_stores WHERE creator_id = %s AND is_connected = 1', (session['user_id'],))
    store = cursor.fetchone()
    
    if not store:
        conn.close()
        return jsonify({'error': 'No Shopify store connected'}), 400
    
    shop_domain = store['shop_domain']
    access_token = store['access_token']
    
    try:
        response = requests.get(
            f"https://{shop_domain}/admin/api/2024-01/orders.json?status=any&limit=50",
            headers={'X-Shopify-Access-Token': access_token}
        )
        
        if response.status_code == 200:
            orders = response.json().get('orders', [])
            synced = 0
            
            for order in orders:
                shopify_order_id = str(order.get('id'))
                
                cursor.execute('SELECT id FROM shopify_orders WHERE shopify_order_id = %s AND creator_id = %s', 
                           (shopify_order_id, session['user_id']))
                existing = cursor.fetchone()
                
                if not existing:
                    customer = order.get('customer', {})
                    line_items = order.get('line_items', [])
                    
                    # Extract product info from first line item
                    product_name = ''
                    product_id = None
                    if line_items:
                        product_name = line_items[0].get('title', '')
                        product_id = line_items[0].get('product_id')
                    
                    # Find vendor_id and dd_code from pushed products
                    vendor_id = None
                    dd_code = None
                    if product_id:
                        cursor.execute('SELECT vendor_id, dd_code FROM shopify_pushed_products WHERE shopify_product_id = %s', (str(product_id),))
                        pushed = cursor.fetchone()
                        if pushed:
                            # Convert sqlite3.Row to dict for .get() method
                            pushed_dict = dict(pushed)
                            vendor_id = pushed_dict.get('vendor_id')
                            dd_code = pushed_dict.get('dd_code')
                    
                    # Extract dd_code from product tags if not found
                    if not dd_code and line_items:
                        tags = line_items[0].get('tags', '') or ''
                        for tag in tags.split(','):
                            if tag.strip().startswith('DD '):
                                dd_code = tag.strip()
                                break
                    
                    cursor.execute('''
                        INSERT INTO shopify_orders 
                        (creator_id, vendor_id, shopify_order_id, order_number, customer_name, customer_email,
                         total_price, currency, product_id, product_name, dd_code, status, fulfillment_status, 
                         line_items, order_data, created_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ''', (
                        session['user_id'],
                        vendor_id,
                        shopify_order_id,
                        order.get('name'),
                        f"{customer.get('first_name', '')} {customer.get('last_name', '')}".strip(),
                        customer.get('email'),
                        order.get('total_price'),
                        order.get('currency', 'USD'),
                        product_id,
                        product_name,
                        dd_code,
                        'pending',
                        order.get('fulfillment_status'),
                        json.dumps(line_items),
                        json.dumps(order),
                        order.get('created_at')
                    ))
                    synced += 1
            
            conn.commit()
            conn.close()
            return jsonify({'success': True, 'synced': synced, 'total': len(orders)})
        else:
            conn.close()
            return jsonify({'error': 'Failed to fetch orders'}), 400
            
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 500

@app.route('/creator/shopify/disconnect', methods=['POST'])
@login_required
@role_required(['creator'])
def disconnect_shopify():
    """Disconnect Shopify store"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM shopify_stores WHERE creator_id = %s', (session['user_id'],))
    conn.commit()
    conn.close()
    
    flash('Shopify store disconnected', 'success')
    return redirect(url_for('shopify_settings'))

@app.route('/webhook/shopify/order', methods=['POST'])
def shopify_webhook():
    """Handle Shopify order webhooks"""
    shop_domain = request.headers.get('X-Shopify-Shop-Domain', '')
    
    hmac_header = request.headers.get('X-Shopify-Hmac-SHA256', '')
    if hmac_header:
        digest = hmac.new(SHOPIFY_API_SECRET.encode(), request.data, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(digest, hmac_header):
            return 'Invalid HMAC', 401
    
    data = request.get_json()
    if not data:
        return 'No data', 400
    
    order = data.get('order', data)
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT creator_id FROM shopify_stores WHERE shop_domain = %s', (shop_domain,))
    store = cursor.fetchone()
    
    if store:
        shopify_order_id = str(order.get('id'))
        customer = order.get('customer', {})
        
        cursor.execute('SELECT id FROM shopify_orders WHERE shopify_order_id = %s', (shopify_order_id,))
        existing = cursor.fetchone()
        
        if not existing:
            line_items = order.get('line_items', [])
            
            # Extract product info from first line item
            product_name = ''
            product_id = None
            if line_items:
                product_name = line_items[0].get('title', '')
                product_id = line_items[0].get('product_id')
            
            # Find vendor_id and dd_code from pushed products
            vendor_id = None
            dd_code = None
            if product_id:
                cursor.execute('SELECT vendor_id, dd_code FROM shopify_pushed_products WHERE shopify_product_id = %s', (str(product_id),))
                pushed = cursor.fetchone()
                if pushed:
                    # Convert sqlite3.Row to dict for .get() method
                    pushed_dict = dict(pushed)
                    vendor_id = pushed_dict.get('vendor_id')
                    dd_code = pushed_dict.get('dd_code')
            
            # Extract dd_code from product tags if not found
            if not dd_code and line_items:
                tags = line_items[0].get('tags', '') or ''
                for tag in tags.split(','):
                    if tag.strip().startswith('DD '):
                        dd_code = tag.strip()
                        break
            
            cursor.execute('''
                INSERT INTO shopify_orders 
                (creator_id, vendor_id, shopify_order_id, order_number, customer_name, customer_email,
                 total_price, currency, product_id, product_name, dd_code, status, fulfillment_status, 
                 line_items, order_data, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', (
                store['creator_id'],
                vendor_id,
                shopify_order_id,
                order.get('name'),
                f"{customer.get('first_name', '')} {customer.get('last_name', '')}".strip(),
                customer.get('email'),
                order.get('total_price'),
                order.get('currency', 'USD'),
                product_id,
                product_name,
                dd_code,
                'pending',
                order.get('fulfillment_status'),
                json.dumps(line_items),
                json.dumps(order),
                order.get('created_at')
            ))
            conn.commit()
    
    conn.close()
    return 'OK', 200


# ============================================================================
# VENDOR API ROUTES
# ============================================================================

@app.route('/vendor/api/upload-image', methods=['POST'])
@login_required
@role_required(['vendor'])
def vendor_api_upload_image():
    """Upload product image"""
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No file uploaded'}), 400
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = int(time.time())
        filename = f"{timestamp}_{filename}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        return jsonify({
            'success': True,
            'filename': filename,
            'url': f'/static/uploads/products/{filename}'  # Full URL for preview
        })
    
    return jsonify({'success': False, 'error': 'File type not allowed'}), 400


@app.route('/vendor/api/delete-image', methods=['POST'])
@login_required
@role_required(['vendor'])
def vendor_api_delete_image():
    """Delete uploaded product image"""
    data = request.get_json() or {}
    filename = data.get('filename', '')
    
    if filename:
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        if os.path.exists(filepath):
            os.remove(filepath)
    
    return jsonify({'success': True})


@app.route('/vendor/api/products/add', methods=['POST'])
@login_required
@role_required(['vendor'])
def vendor_api_products_add():
    """Add product via API"""
    print("[API] ========== /vendor/api/products/add CALLED ==========")
    try:
        data = request.get_json()
        print(f"[API] Raw JSON received: {data}")
        
        if data is None:
            print("[API] ERROR: request.get_json() returned None!")
            return jsonify({'success': False, 'error': 'No JSON data received'}), 400
        
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        category = data.get('category', '').strip()
        price_raw = data.get('price', 0)
        cost_price_raw = data.get('cost_price', 0)
        stock_raw = data.get('stock', 0)
        images = data.get('images', [])
        
        print(f"[API] Extracted fields: name={name}, category={category}")
        print(f"[API] Raw numbers: price={price_raw}, cost_price={cost_price_raw}, stock={stock_raw}")
        print(f"[API] Images count: {len(images)}")
        
        if not name:
            print("[API] ERROR: Product name is empty")
            return jsonify({'success': False, 'error': 'Product name required'}), 400
        if not category:
            print("[API] ERROR: Category is empty")
            return jsonify({'success': False, 'error': 'Category required'}), 400
        
        # Convert to numbers
        try:
            price = float(price_raw)
            cost_price = float(cost_price_raw)
            stock = int(stock_raw)
            print(f"[API] Converted: price={price}, cost_price={cost_price}, stock={stock}")
        except Exception as conv_err:
            print(f"[API] ERROR converting numbers: {conv_err}")
            return jsonify({'success': False, 'error': f'Invalid number: {conv_err}'}), 400
        
        # Check table columns
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SHOW COLUMNS FROM products")
        columns = cursor.fetchall()
        print(f"[API] Products table columns: {[c[1] for c in columns]}")
        
        print(f"[API] Inserting product: vendor_id={session['user_id']}")
        cursor.execute('''
            INSERT INTO products (vendor_id, name, description, category, price, cost_price, stock, images, status, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'pending', CURRENT_TIMESTAMP)
        ''', (session['user_id'], name, description, category, price, cost_price, stock, json.dumps(images)))
        conn.commit()
        product_id = cursor.lastrowid
        conn.close()
        
        print(f"[API] SUCCESS! Product ID: {product_id}")
        return jsonify({'success': True, 'message': 'Product added successfully', 'product_id': product_id})
    except Exception as e:
        import traceback
        print(f"[API] ======= EXCEPTION =======")
        print(f"[API] Error: {str(e)}")
        print(f"[API] Traceback:\n{traceback.format_exc()}")
        print(f"[API] ==========================")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/vendor/api/orders', methods=['GET'])
@login_required
@role_required(['vendor'])
def vendor_api_orders():
    """Get all orders for vendor"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Get orders where vendor_id matches current user
    cursor.execute('''
        SELECT * FROM shopify_orders 
        WHERE vendor_id = %s 
        ORDER BY created_at DESC
    ''', (session['user_id'],))
    orders = cursor.fetchall()
    
    orders_list = []
    for order in orders:
        order_dict = dict(order)
        # Get timeline for this order
        cursor.execute('''
            SELECT * FROM order_timeline 
            WHERE order_id = %s 
            ORDER BY created_at ASC
        ''', (order_dict['id'],))
        order_dict['timeline'] = [dict(t) for t in cursor.fetchall()]
        orders_list.append(order_dict)
    
    conn.close()
    return jsonify({'success': True, 'orders': orders_list})


@app.route('/vendor/api/order/<int:order_id>/accept', methods=['POST'])
@login_required
@role_required(['vendor'])
def vendor_api_order_accept(order_id):
    """Vendor accepts order"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Verify order belongs to this vendor
    cursor.execute('SELECT * FROM shopify_orders WHERE id = %s AND vendor_id = %s', 
                   (order_id, session['user_id']))
    order = cursor.fetchone()
    
    if not order:
        conn.close()
        return jsonify({'error': 'Order not found'}), 404
    
    # Update order status
    cursor.execute('''
        UPDATE shopify_orders 
        SET status = 'processing', 
            fulfillment_status = 'accepted'
        WHERE id = %s
    ''', (order_id,))
    
    # Add timeline entry
    cursor.execute('''
        INSERT INTO order_timeline (order_id, status, message, created_by)
        VALUES (%s, 'processing', 'Order accepted by vendor', %s)
    ''', (order_id, session['user_name']))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Order accepted'})


@app.route('/vendor/api/order/<int:order_id>/reject', methods=['POST'])
@login_required
@role_required(['vendor'])
def vendor_api_order_reject(order_id):
    """Vendor rejects order"""
    conn = get_db()
    cursor = conn.cursor()
    
    data = request.get_json() or {}
    reason = data.get('reason', 'No reason provided')
    
    # Verify order belongs to this vendor
    cursor.execute('SELECT * FROM shopify_orders WHERE id = %s AND vendor_id = %s', 
                   (order_id, session['user_id']))
    order = cursor.fetchone()
    
    if not order:
        conn.close()
        return jsonify({'error': 'Order not found'}), 404
    
    # Update order status
    cursor.execute('''
        UPDATE shopify_orders 
        SET status = 'cancelled',
            fulfillment_status = 'rejected'
        WHERE id = %s
    ''', (order_id,))
    
    # Add timeline entry
    cursor.execute('''
        INSERT INTO order_timeline (order_id, status, message, created_by)
        VALUES (%s, 'cancelled', %s, %s)
    ''', (order_id, f'Order rejected: {reason}', session['user_name']))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Order rejected'})


@app.route('/vendor/api/order/<int:order_id>/ship', methods=['POST'])
@login_required
@role_required(['vendor'])
def vendor_api_order_ship(order_id):
    """Vendor marks order as shipped with tracking"""
    conn = get_db()
    cursor = conn.cursor()
    
    data = request.get_json() or {}
    tracking_id = data.get('tracking_id', '')
    courier_name = data.get('courier_name', '')
    
    if not tracking_id or not courier_name:
        conn.close()
        return jsonify({'error': 'Tracking ID and Courier name required'}), 400
    
    # Verify order belongs to this vendor
    cursor.execute('SELECT * FROM shopify_orders WHERE id = %s AND vendor_id = %s', 
                   (order_id, session['user_id']))
    order = cursor.fetchone()
    
    if not order:
        conn.close()
        return jsonify({'error': 'Order not found'}), 404
    
    # Update order status
    cursor.execute('''
        UPDATE shopify_orders 
        SET status = 'shipped',
            fulfillment_status = 'shipped',
            tracking_id = %s,
            courier_name = %s,
            shipped_at = CURRENT_TIMESTAMP
        WHERE id = %s
    ''', (tracking_id, courier_name, order_id))
    
    # Add timeline entry
    cursor.execute('''
        INSERT INTO order_timeline (order_id, status, message, created_by)
        VALUES (%s, 'shipped', %s, %s)
    ''', (order_id, f'Order shipped via {courier_name}. Tracking: {tracking_id}', 
          session['user_name']))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Order marked as shipped'})


@app.route('/vendor/api/order/<int:order_id>/deliver', methods=['POST'])
@login_required
@role_required(['vendor'])
def vendor_api_order_deliver(order_id):
    """Vendor marks order as delivered"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Verify order belongs to this vendor
    cursor.execute('SELECT * FROM shopify_orders WHERE id = %s AND vendor_id = %s', 
                   (order_id, session['user_id']))
    order = cursor.fetchone()
    
    if not order:
        conn.close()
        return jsonify({'error': 'Order not found'}), 404
    
    # Update order status
    cursor.execute('''
        UPDATE shopify_orders 
        SET status = 'delivered',
            fulfillment_status = 'delivered',
            delivered_at = CURRENT_TIMESTAMP
        WHERE id = %s
    ''', (order_id,))
    
    # Add timeline entry
    cursor.execute('''
        INSERT INTO order_timeline (order_id, status, message, created_by)
        VALUES (%s, 'delivered', 'Order delivered successfully', %s)
    ''', (order_id, session['user_name']))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Order marked as delivered'})


# ============================================================================
# ADMIN API ROUTES
# ============================================================================

@app.route('/admin/api/orders', methods=['GET'])
@login_required
@role_required(['admin'])
def admin_api_orders():
    """Get all orders for admin"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT o.*, u.name as vendor_name, u2.name as creator_name
        FROM shopify_orders o
        LEFT JOIN users u ON o.vendor_id = u.id
        LEFT JOIN users u2 ON o.creator_id = u2.id
        ORDER BY o.created_at DESC
    ''')
    orders = cursor.fetchall()
    
    orders_list = []
    for order in orders:
        order_dict = dict(order)
        # Get timeline for this order
        cursor.execute('''
            SELECT * FROM order_timeline 
            WHERE order_id = %s 
            ORDER BY created_at ASC
        ''', (order_dict['id'],))
        order_dict['timeline'] = [dict(t) for t in cursor.fetchall()]
        orders_list.append(order_dict)
    
    conn.close()
    return jsonify({'success': True, 'orders': orders_list})


@app.route('/admin/api/products/pending', methods=['GET'])
@login_required
@role_required(['admin'])
def admin_api_pending_products():
    """Get pending products for admin approval"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT p.*, u.name as vendor_name
        FROM products p
        LEFT JOIN users u ON p.vendor_id = u.id
        WHERE p.status = 'pending' OR p.status IS NULL
        ORDER BY p.created_at DESC
    ''')
    products = cursor.fetchall()
    
    products_list = [dict(p) for p in products]
    
    conn.close()
    return jsonify({'success': True, 'products': products_list})


@app.route('/admin/api/product/<int:product_id>/approve', methods=['POST'])
@login_required
@role_required(['admin'])
def admin_api_product_approve(product_id):
    """Admin approves vendor product"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Update product status
    cursor.execute('''
        UPDATE products 
        SET status = 'active'
        WHERE id = %s
    ''', (product_id,))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Product approved'})


@app.route('/admin/api/product/<int:product_id>/reject', methods=['POST'])
@login_required
@role_required(['admin'])
def admin_api_product_reject(product_id):
    """Admin rejects vendor product"""
    conn = get_db()
    cursor = conn.cursor()
    
    data = request.get_json() or {}
    reason = data.get('reason', 'No reason provided')
    
    # Update product status
    cursor.execute('''
        UPDATE products 
        SET status = 'rejected'
        WHERE id = %s
    ''', (product_id,))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': f'Product rejected: {reason}'})


# ============================================================================
# CREATOR API ROUTES
# ============================================================================

@app.route('/creator/api/orders', methods=['GET'])
@login_required
@role_required(['creator'])
def creator_api_orders():
    """Get all orders for creator"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT o.*, u.name as vendor_name
        FROM shopify_orders o
        LEFT JOIN users u ON o.vendor_id = u.id
        WHERE o.creator_id = %s
        ORDER BY o.created_at DESC
    ''', (session['user_id'],))
    orders = cursor.fetchall()
    
    orders_list = []
    for order in orders:
        order_dict = dict(order)
        # Get timeline for this order
        cursor.execute('''
            SELECT * FROM order_timeline 
            WHERE order_id = %s 
            ORDER BY created_at ASC
        ''', (order_dict['id'],))
        order_dict['timeline'] = [dict(t) for t in cursor.fetchall()]
        orders_list.append(order_dict)
    
    conn.close()
    return jsonify({'success': True, 'orders': orders_list})


# ============================================================================
# ORDER TIMELINE API
# ============================================================================

@app.route('/api/order/<int:order_id>/timeline', methods=['GET'])
@login_required
def api_order_timeline(order_id):
    """Get timeline for specific order"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM order_timeline 
        WHERE order_id = %s 
        ORDER BY created_at ASC
    ''', (order_id,))
    timeline = cursor.fetchall()
    
    conn.close()
    return jsonify({'success': True, 'timeline': [dict(t) for t in timeline]})


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(e):
    return render_template('errors/404.html'), 404

# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)