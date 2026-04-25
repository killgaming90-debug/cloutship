#!/usr/bin/env python3
"""
Database Fix Script for Shopify Integration
Run this script to add missing columns without losing data
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'cloutship.db')

def fix_database():
    print("Starting database fix...")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Fix shopify_stores table
    print("\n[1/4] Checking shopify_stores table...")
    try:
        cursor.execute("ALTER TABLE shopify_stores ADD COLUMN is_connected INTEGER DEFAULT 1")
        print("  Added is_connected column")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e).lower():
            print("  is_connected column already exists")
        else:
            print(f"  Error: {e}")
    
    try:
        cursor.execute("ALTER TABLE shopify_stores ADD COLUMN shop_name TEXT")
        print("  Added shop_name column")
    except sqlite3.OperationalError as e:
        if "duplicate column name" not in str(e).lower():
            print(f"  Error: {e}")
    
    # Fix shopify_orders table  
    print("\n[2/4] Checking shopify_orders table...")
    try:
        cursor.execute("ALTER TABLE shopify_orders ADD COLUMN creator_id INTEGER")
        print("  Added creator_id column")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e).lower():
            print("  creator_id column already exists")
        else:
            print(f"  Error: {e}")
    
    try:
        cursor.execute("ALTER TABLE shopify_orders ADD COLUMN fulfillment_status TEXT")
        print("  Added fulfillment_status column")
    except sqlite3.OperationalError as e:
        if "duplicate column name" not in str(e).lower():
            print(f"  Error: {e}")
    
    # Fix shopify_pushed_products table
    print("\n[3/4] Checking shopify_pushed_products table...")
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS shopify_pushed_products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                creator_id INTEGER NOT NULL,
                product_title TEXT NOT NULL,
                product_price REAL,
                product_description TEXT,
                shopify_product_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print("  Created shopify_pushed_products table (if not exists)")
    except Exception as e:
        print(f"  Error: {e}")
    
    # Create indexes
    print("\n[4/4] Creating indexes...")
    try:
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_shopify_orders_creator ON shopify_orders(creator_id)")
        print("  Created index on shopify_orders.creator_id")
    except Exception as e:
        print(f"  Error: {e}")
    
    try:
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_shopify_orders_shopify ON shopify_orders(shopify_order_id)")
        print("  Created index on shopify_orders.shopify_order_id")
    except Exception as e:
        print(f"  Error: {e}")
    
    conn.commit()
    
    # Verify tables
    print("\n[VERIFICATION] Checking tables...")
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'shopify%'")
    tables = cursor.fetchall()
    print(f"  Shopify tables: {[t[0] for t in tables]}")
    
    for table in tables:
        cursor.execute(f"PRAGMA table_info({table[0]})")
        columns = cursor.fetchall()
        print(f"  {table[0]} columns: {[c[1] for c in columns]}")
    
    conn.close()
    print("\n✅ Database fix complete!")
    print("\nTo run the app: python app.py")

if __name__ == '__main__':
    fix_database()