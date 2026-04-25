#!/usr/bin/env python3
"""
Database Setup Script for CloutShip
Creates tables and adds test users
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'cloutship.db')

def setup_database():
    print("[1] Creating database tables...")
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'creator',
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Products table (for catalog)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            vendor_id INTEGER,
            category TEXT,
            image_url TEXT,
            stock INTEGER DEFAULT 0,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor_id INTEGER NOT NULL,
            balance REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Shopify stores table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS shopify_stores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            creator_id INTEGER NOT NULL,
            shopify_order_id TEXT NOT NULL,
            order_number TEXT,
            customer_name TEXT,
            customer_email TEXT,
            total_price REAL,
            currency TEXT DEFAULT 'USD',
            fulfillment_status TEXT,
            line_items TEXT,
            order_data TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Shopify pushed products table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS shopify_pushed_products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            creator_id INTEGER NOT NULL,
            product_title TEXT NOT NULL,
            product_price REAL,
            product_description TEXT,
            shopify_product_id TEXT,
            pushed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    print("   Tables created successfully")
    
    # Add test users with correct credentials
    print("[2] Creating test users...")
    test_users = [
        ('Manish Creator', 'manish@cloutship.com', 'password123', 'creator'),
        ('ABC Tools Vendor', 'abctools@vendor.com', 'password123', 'vendor'),
        ('Admin User', 'admin@cloutship.com', 'password123', 'admin')
    ]
    
    for name, email, password, role in test_users:
        cursor.execute('''
            INSERT OR REPLACE INTO users (name, email, password, role)
            VALUES (?, ?, ?, ?)
        ''', (name, email, password, role))
        print(f"   {role.title()}: {email} / {password}")
    
    # Create vendor wallets
    print("[3] Creating vendor wallets...")
    cursor.execute('SELECT id FROM users WHERE role = ?', ('vendor',))
    vendors = cursor.fetchall()
    for vendor in vendors:
        cursor.execute('''
            INSERT OR IGNORE INTO vendor_wallet (vendor_id, balance)
            VALUES (?, ?)
        ''', (vendor['id'], 0.0))
    
    conn.commit()
    conn.close()
    print("\n[DONE] Database setup complete!")
    print("Run: python app.py")
    print("Then login at: http://localhost:5000/login")
    print("\nTest Credentials:")
    print("  Creator: manish@cloutship.com / password123")
    print("  Vendor:  abctools@vendor.com / password123")
    print("  Admin:   admin@cloutship.com / password123")

if __name__ == '__main__':
    setup_database()