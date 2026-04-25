import sqlite3

conn = sqlite3.connect('cloutship.db')
cursor = conn.cursor()

# Add Shopify stores table
cursor.execute('''
CREATE TABLE IF NOT EXISTS shopify_stores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    creator_id INTEGER NOT NULL,
    shop_domain TEXT NOT NULL,
    access_token TEXT NOT NULL,
    shop_name TEXT,
    is_connected BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
''')

# Add Shopify orders table
cursor.execute('''
CREATE TABLE IF NOT EXISTS shopify_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    creator_id INTEGER NOT NULL,
    shopify_order_id TEXT NOT NULL,
    order_number TEXT,
    customer_name TEXT,
    customer_email TEXT,
    total_price REAL,
    currency TEXT,
    fulfillment_status TEXT,
    line_items TEXT,
    order_data TEXT,
    created_at TIMESTAMP,
    synced_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
''')

# Add pushed products table
cursor.execute('''
CREATE TABLE IF NOT EXISTS shopify_pushed_products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    creator_id INTEGER NOT NULL,
    product_title TEXT,
    product_price REAL,
    product_description TEXT,
    shopify_product_id TEXT,
    pushed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
''')

conn.commit()
conn.close()
print("✅ Shopify tables added successfully!")