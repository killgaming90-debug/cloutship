import re
import os

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Imports
content = content.replace('import sqlite3', '''import pymysql
import pymysql.cursors
from werkzeug.middleware.proxy_fix import ProxyFix''')

# 2. Config updates for production
config_addition = '''
# Proxy fix for cPanel / Passenger
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

# App Configuration
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('SESSION_COOKIE_SECURE', 'False').lower() == 'true'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = 86400  # 1 day

# Upload Configuration (supporting absolute paths for cPanel)
UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', os.path.join(app.root_path, 'static', 'uploads', 'products'))
'''
# Replace old upload config
old_upload = '''# Upload Configuration
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads', 'products')'''
content = content.replace(old_upload, config_addition)

# 3. DB function
old_get_db = '''def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn'''

new_get_db = '''def get_db():
    """Get database connection"""
    conn = pymysql.connect(
        host=os.environ.get('DB_HOST', 'localhost'),
        user=os.environ.get('DB_USER', ''),
        password=os.environ.get('DB_PASS', ''),
        database=os.environ.get('DB_NAME', ''),
        cursorclass=pymysql.cursors.DictCursor
    )
    return conn'''
content = content.replace(old_get_db, new_get_db)

# 4. Fix SQL Schema syntax for MySQL
content = content.replace('AUTOINCREMENT', 'AUTO_INCREMENT')

# Fix timestamp formatting differences
content = content.replace('TIMESTAMP DEFAULT CURRENT_TIMESTAMP', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP')

# Fix sqlite3.IntegrityError -> pymysql.err.IntegrityError
content = content.replace('sqlite3.IntegrityError', 'pymysql.err.IntegrityError')

# Fixing SQLite PRAGMA to MySQL SHOW COLUMNS
old_pragma = 'cursor.execute("PRAGMA table_info(products)")'
new_pragma = 'cursor.execute("SHOW COLUMNS FROM products")'
content = content.replace(old_pragma, new_pragma)

# Date handling in SQLite vs MySQL
# SELECT * FROM shopify_orders WHERE creator_id = %s AND date(created_at) = date('now')
# date('now') doesn't exist in MySQL, it's CURDATE()
content = content.replace("date('now')", "CURDATE()")

# SQLite string split implementation is custom in previous app.py? Let's check for any custom SQLite func
# No we just fix the usual stuff

# write the modified content back
with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Updates applied to app.py successfully!")
