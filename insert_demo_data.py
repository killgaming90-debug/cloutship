#!/usr/bin/env python3
"""
Insert Demo Data for CloutShip
Populates database with sample products, orders, and wallet balance
"""

import sqlite3
import os
from datetime import datetime, timedelta
import random

DB_PATH = os.path.join(os.path.dirname(__file__), 'cloutship.db')

def insert_demo_data():
    print("[1] Connecting to database...")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Get creator user id
    cursor.execute("SELECT id FROM users WHERE email = ?", ('manish@cloutship.com',))
    creator = cursor.fetchone()
    if not creator:
        print("   ERROR: Creator user not found! Run setup_database.py first")
        return
    
    creator_id = creator['id']
    print(f"   Creator ID: {creator_id}")
    
    # Insert demo products
    print("[2] Inserting demo products...")
    demo_products = [
        ('Wireless Bluetooth Earbuds', 'High-quality wireless earbuds with noise cancellation', 1299.00, creator_id, 'Electronics', 'https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=400', 50),
        ('Smart Fitness Watch', 'Track your fitness goals with this advanced smartwatch', 2499.00, creator_id, 'Electronics', 'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400', 30),
        ('Premium Laptop Stand', 'Ergonomic aluminum laptop stand for better posture', 899.00, creator_id, 'Accessories', 'https://images.unsplash.com/photo-1616353329437-9753b5d81d7e?w=400', 100),
        ('USB-C Hub 7-in-1', 'Multi-port USB-C hub with HDMI, USB, and SD card reader', 1599.00, creator_id, 'Electronics', 'https://images.unsplash.com/photo-1625723044782-40de1b39c69b?w=400', 40),
        ('Mechanical Keyboard', 'RGB backlit mechanical keyboard with blue switches', 3499.00, creator_id, 'Electronics', 'https://images.unsplash.com/photo-1595225476474-87563907a212?w=400', 25),
        ('Phone Camera Lens Kit', '3-in-1 clip-on lens kit for mobile photography', 799.00, creator_id, 'Mobile Accessories', 'https://images.unsplash.com/photo-1516035069371-29a1b244cc32?w=400', 60),
        ('Portable Power Bank 20000mAh', 'High capacity power bank with fast charging', 1299.00, creator_id, 'Electronics', 'https://images.unsplash.com/photo-1609592424303-28ed77b5c00c?w=400', 45),
        ('Wireless Mouse', 'Ergonomic wireless mouse with precision tracking', 599.00, creator_id, 'Accessories', 'https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=400', 80),
    ]
    
    cursor.execute("DELETE FROM products WHERE vendor_id = ?", (creator_id,))
    
    for name, desc, price, vendor, category, image, stock in demo_products:
        cursor.execute('''
            INSERT INTO products (name, description, price, vendor_id, category, image_url, stock, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'active', ?)
        ''', (name, desc, price, vendor, category, image, stock, 
              (datetime.now() - timedelta(days=random.randint(1, 30))).isoformat()))
    
    conn.commit()
    print(f"   Added {len(demo_products)} products")
    
    # Insert demo orders
    print("[3] Inserting demo orders...")
    statuses = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']
    customers = [
        ('Rahul Sharma', 'rahul@example.com'),
        ('Priya Patel', 'priya@example.com'),
        ('Amit Kumar', 'amit@example.com'),
        ('Sneha Gupta', 'sneha@example.com'),
        ('Vikram Singh', 'vikram@example.com'),
        ('Neha Verma', 'neha@example.com'),
        ('Rajesh Khanna', 'rajesh@example.com'),
        ('Anita Desai', 'anita@example.com'),
    ]
    
    cursor.execute("DELETE FROM orders WHERE vendor_id = ?", (creator_id,))
    
    today = datetime.now()
    for i in range(15):
        customer = random.choice(customers)
        status = random.choice(statuses)
        amount = random.choice([599, 899, 1299, 1599, 2499, 3499, 799, 1299])
        days_ago = random.randint(0, 30)
        created_at = (today - timedelta(days=days_ago)).isoformat()
        
        cursor.execute('''
            INSERT INTO orders (vendor_id, customer_name, customer_email, total_amount, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (creator_id, customer[0], customer[1], amount, status, created_at))
    
    conn.commit()
    print(f"   Added 15 orders")
    
    # Update wallet balance
    print("[4] Setting up wallet...")
    cursor.execute("DELETE FROM vendor_wallet WHERE vendor_id = ?", (creator_id,))
    cursor.execute('''
        INSERT INTO vendor_wallet (vendor_id, balance, created_at)
        VALUES (?, ?, ?)
    ''', (creator_id, 15420.50, datetime.now().isoformat()))
    conn.commit()
    print("   Wallet balance: Rs. 15,420.50")
    
    # Insert some Shopify orders
    print("[5] Inserting demo Shopify orders...")
    cursor.execute("DELETE FROM shopify_orders WHERE creator_id = ?", (creator_id,))
    
    shopify_customers = [
        ('John Doe', 'john@shopify.com'),
        ('Jane Smith', 'jane@shopify.com'),
        ('Mike Johnson', 'mike@shopify.com'),
        ('Sarah Williams', 'sarah@shopify.com'),
    ]
    
    for i in range(8):
        customer = random.choice(shopify_customers)
        order_num = f"#10{50+i}"
        amount = round(random.uniform(29.99, 199.99), 2)
        days_ago = random.randint(0, 14)
        created_at = (today - timedelta(days=days_ago)).isoformat()
        
        cursor.execute('''
            INSERT INTO shopify_orders 
            (creator_id, shopify_order_id, order_number, customer_name, customer_email,
             total_price, currency, fulfillment_status, line_items, order_data, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'USD', ?, ?, ?, ?)
        ''', (
            creator_id,
            f"{5000000000 + i}",
            order_num,
            customer[0],
            customer[1],
            amount,
            random.choice(['fulfilled', 'unfulfilled', 'partial']),
            '[]',
            '{}',
            created_at
        ))
    
    conn.commit()
    print(f"   Added 8 Shopify orders")
    
    # Summary
    print("\n[DONE] Demo data inserted successfully!")
    print("\nSummary:")
    cursor.execute("SELECT COUNT(*) FROM products WHERE vendor_id = ?", (creator_id,))
    print(f"  Products: {cursor.fetchone()[0]}")
    cursor.execute("SELECT COUNT(*) FROM orders WHERE vendor_id = ?", (creator_id,))
    print(f"  Orders: {cursor.fetchone()[0]}")
    cursor.execute("SELECT COUNT(*) FROM shopify_orders WHERE creator_id = ?", (creator_id,))
    print(f"  Shopify Orders: {cursor.fetchone()[0]}")
    cursor.execute("SELECT balance FROM vendor_wallet WHERE vendor_id = ?", (creator_id,))
    wallet = cursor.fetchone()
    print(f"  Wallet: Rs. {wallet['balance'] if wallet else 0:.2f}")
    
    conn.close()

if __name__ == '__main__':
    insert_demo_data()
    print("\nRun: python app.py")
    print("Login with: manish@cloutship.com / password123")
    print("Dashboard will show all stats and data!")
