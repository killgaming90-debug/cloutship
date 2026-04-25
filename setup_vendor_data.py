import sqlite3
import os
from datetime import datetime, timedelta

db_path = 'cloutship.db'
if not os.path.exists(db_path):
    print(f'Database not found at {db_path}')
    exit(1)

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Get vendor
cursor.execute("SELECT id FROM users WHERE email=?", ('abctools@vendor.com',))
vendor_row = cursor.fetchone()
if not vendor_row:
    print("Vendor not found - creating vendor user first")
    cursor.execute('''INSERT INTO users (email, password, name, role, status) 
                      VALUES (?, ?, ?, ?, ?)''',
                   ('abctools@vendor.com', 'scrypt:32768:8:1$...', 'ABC Tools', 'vendor', 'active'))
    v_id = cursor.lastrowid
else:
    v_id = vendor_row['id']
print(f"Vendor ID: {v_id}")

# Get or create creator
cursor.execute("SELECT id FROM users WHERE role=? LIMIT 1", ('creator',))
creator_row = cursor.fetchone()
if not creator_row:
    cursor.execute('''INSERT INTO users (email, password, name, role, status) 
                      VALUES (?, ?, ?, ?, ?)''',
                   ('demo@creator.com', 'scrypt:32768:8:1$...', 'Demo Creator', 'creator', 'active'))
    c_id = cursor.lastrowid
else:
    c_id = creator_row['id']
print(f"Creator ID: {c_id}")

# Clear existing test data for clean slate
cursor.execute("DELETE FROM products WHERE vendor_id=?", (v_id,))
print("Cleared existing vendor products")

# Add sample products matching actual DB schema
products_data = [
    ('Premium Cotton T-Shirt', 'Fashion', 'High quality 100% cotton oversized t-shirt', 999, 599, 50, 0.3, '30x20x5', 3),
    ('Wireless Bluetooth Earbuds', 'Electronics', 'True wireless earbuds with 20hr battery', 2499, 1499, 30, 0.1, '10x8x4', 2),
    ('Stainless Steel Water Bottle', 'Home & Kitchen', '1L insulated bottle keeps drinks cold 24hrs', 799, 399, 100, 0.5, '25x8x8', 3),
    ('Yoga Mat Premium', 'Sports', '6mm thick anti-slip exercise mat', 1299, 699, 25, 0.8, '60x15x15', 2),
    ('Organic Face Cream', 'Beauty', 'Natural moisturizing cream for all skin types', 599, 299, 40, 0.2, '8x8x8', 2),
]

product_ids = []
for name, category, desc, price, cost, stock, weight, dims, days in products_data:
    cursor.execute('''INSERT INTO products 
        (name, category, description, price, cost_price, stock, weight, dimensions, shipping_days, vendor_id, status) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
        (name, category, desc, price, cost, stock, weight, dims, days, v_id, 'approved'))
    product_ids.append(cursor.lastrowid)
    print(f"Added product: {name}")

# Add orders for these products
orders_data = [
    ('ORD-1001', 'John Doe', 'john@example.com', '9876543210', '123 Main St, Delhi 110001', product_ids[0], 999, 'pending', 99.9),
    ('ORD-1002', 'Jane Smith', 'jane@example.com', '9876543211', '456 Park Ave, Mumbai 400001', product_ids[1], 2499, 'pending', 249.9),
    ('ORD-2001', 'Bob Wilson', 'bob@example.com', '9876543212', '789 Lake Rd, Bangalore 560001', product_ids[0], 999, 'shipped', 99.9),
    ('ORD-2002', 'Alice Brown', 'alice@example.com', '9876543213', '321 Hill View, Pune 411001', product_ids[2], 799, 'delivered', 79.9),
    ('ORD-2003', 'Charlie Davis', 'charlie@example.com', '9876543214', '654 Beach Rd, Chennai 600001', product_ids[3], 1299, 'delivered', 129.9),
]

shipped_order_ids = []
for order_num, cust_name, cust_email, cust_phone, cust_addr, prod_id, total, status, commission in orders_data:
    cursor.execute('''INSERT INTO orders 
        (order_number, customer_name, customer_email, customer_phone, customer_address, 
         product_id, quantity, total_amount, status, platform_commission, creator_id, created_at) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (order_num, cust_name, cust_email, cust_phone, cust_addr, 
         prod_id, 1, total, status, commission, c_id, datetime.now() - timedelta(days=5)))
    order_id = cursor.lastrowid
    if status == 'shipped':
        shipped_order_ids.append(order_id)
    print(f"Added order: {order_num} - {status}")

# Create shipments table and add records for shipped orders
cursor.execute('''CREATE TABLE IF NOT EXISTS external_shipments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_order_id INTEGER NOT NULL,
    courier TEXT NOT NULL,
    tracking_id TEXT NOT NULL,
    status TEXT DEFAULT 'in_transit',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)''')

for order_id in shipped_order_ids:
    cursor.execute('''INSERT INTO external_shipments 
        (external_order_id, courier, tracking_id, status) 
        VALUES (?, ?, ?, ?)''', 
        (order_id, 'Delhivery', f'DEL{100000 + order_id}', 'in_transit'))
    print(f"Added shipment for order {order_id}")

# Create payouts table and add sample payout
cursor.execute('''CREATE TABLE IF NOT EXISTS vendor_payouts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vendor_id INTEGER NOT NULL,
    amount REAL NOT NULL,
    status TEXT DEFAULT 'pending',
    payout_method TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)''')

cursor.execute('''INSERT INTO vendor_payouts (vendor_id, amount, status, payout_method) 
                  VALUES (?, ?, ?, ?)''',
               (v_id, 2500.00, 'pending', 'Bank Transfer'))
print("Added sample payout request")

# Create returns table
cursor.execute('''CREATE TABLE IF NOT EXISTS returns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    vendor_id INTEGER NOT NULL,
    reason TEXT,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)''')

# Add a sample return
if orders_data:
    cursor.execute('''INSERT INTO returns (order_id, product_id, vendor_id, reason, status) 
                      VALUES (?, ?, ?, ?, ?)''',
                   (1, product_ids[0], v_id, 'Product damaged in transit', 'pending'))
    print("Added sample return")

conn.commit()
conn.close()
print("\nVendor test data setup complete!")
print(f"- {len(products_data)} products added")
print(f"- {len(orders_data)} orders added")
print(f"- {len(shipped_order_ids)} shipments added")
print("- 1 payout request added")
print("- 1 return added")
