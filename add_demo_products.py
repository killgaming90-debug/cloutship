#!/usr/bin/env python3
"""
Add Demo Products to CloutShip Database
Run this script to insert sample products for testing
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'cloutship.db')

def add_demo_products():
    print("=" * 60)
    print("ADDING DEMO PRODUCTS TO CLOUTSHIP DATABASE")
    print("=" * 60)
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Step 1: Check if cost_price column exists, if not add it
    print("\n[1] Checking database schema...")
    cursor.execute("PRAGMA table_info(products)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if 'cost_price' not in columns:
        print("   Adding 'cost_price' column to products table...")
        cursor.execute("ALTER TABLE products ADD COLUMN cost_price REAL DEFAULT 0")
        conn.commit()
        print("   ✓ Column added")
    else:
        print("   ✓ cost_price column already exists")
    
    # Step 2: Get the creator user ID (manish@cloutship.com)
    print("\n[2] Finding creator user...")
    cursor.execute("SELECT id FROM users WHERE email = ?", ('manish@cloutship.com',))
    creator = cursor.fetchone()
    
    if not creator:
        # Try to get any creator
        cursor.execute("SELECT id FROM users WHERE role = ? LIMIT 1", ('creator',))
        creator = cursor.fetchone()
        
        if not creator:
            print("   ✗ ERROR: No creator user found! Please run setup_database.py first")
            conn.close()
            return
    
    creator_id = creator['id']
    print(f"   ✓ Creator ID: {creator_id}")
    
    # Step 3: Clear existing products by this creator (optional - remove if you want to keep existing)
    print("\n[3] Clearing existing products...")
    cursor.execute("DELETE FROM products WHERE vendor_id = ?", (creator_id,))
    deleted_count = cursor.rowcount
    print(f"   ✓ Cleared {deleted_count} existing products")
    
    # Step 4: Insert demo products
    print("\n[4] Inserting demo products...")
    
    demo_products = [
        {
            'name': 'Plant Growth Supplement',
            'category': 'Gardening',
            'price': 299,
            'cost_price': 150,
            'stock': 100,
            'description': 'Organic plant growth supplement for healthy plants and better yield.',
            'image_url': 'https://images.unsplash.com/photo-1466692476868-aef1dfb1e735?w=400'
        },
        {
            'name': 'Organic Fertilizer',
            'category': 'Gardening',
            'price': 399,
            'cost_price': 210,
            'stock': 150,
            'description': '100% organic fertilizer for all types of plants and gardens.',
            'image_url': 'https://images.unsplash.com/photo-1416879595882-3373a0480b5b?w=400'
        },
        {
            'name': 'Garden Tool Set',
            'category': 'Gardening',
            'price': 899,
            'cost_price': 494,
            'stock': 50,
            'description': 'Complete garden tool set including shovel, rake, trowel, and gloves.',
            'image_url': 'https://images.unsplash.com/photo-1416879595882-3373a0480b5b?w=400'
        },
        {
            'name': 'Flower Seeds Pack',
            'category': 'Gardening',
            'price': 249,
            'cost_price': 195,
            'stock': 200,
            'description': 'Mixed flower seeds pack with 10+ varieties of beautiful flowers.',
            'image_url': 'https://images.unsplash.com/photo-1490750967868-88aa4486c946?w=400'
        },
        {
            'name': 'Wireless Earbuds',
            'category': 'Electronics',
            'price': 1299,
            'cost_price': 699,
            'stock': 75,
            'description': 'High-quality wireless earbuds with noise cancellation and long battery life.',
            'image_url': 'https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=400'
        },
        {
            'name': 'Smart Watch',
            'category': 'Electronics',
            'price': 2499,
            'cost_price': 1299,
            'stock': 40,
            'description': 'Feature-rich smart watch with fitness tracking and health monitoring.',
            'image_url': 'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400'
        },
        {
            'name': 'Yoga Mat',
            'category': 'Sports',
            'price': 599,
            'cost_price': 299,
            'stock': 120,
            'description': 'Premium non-slip yoga mat for home and gym workouts.',
            'image_url': 'https://images.unsplash.com/photo-1601925260368-ae2f83cf8b7f?w=400'
        },
        {
            'name': 'Face Cream',
            'category': 'Beauty',
            'price': 349,
            'cost_price': 149,
            'stock': 80,
            'description': 'Nourishing face cream for glowing and healthy skin.',
            'image_url': 'https://images.unsplash.com/photo-1556228720-195a672e8a03?w=400'
        }
    ]
    
    inserted_count = 0
    for product in demo_products:
        cursor.execute('''
            INSERT INTO products 
            (name, description, price, cost_price, vendor_id, category, image_url, stock, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?)
        ''', (
            product['name'],
            product['description'],
            product['price'],
            product['cost_price'],
            creator_id,
            product['category'],
            product['image_url'],
            product['stock'],
            datetime.now().isoformat()
        ))
        inserted_count += 1
        print(f"   ✓ Added: {product['name']} (₹{product['price']})")
    
    conn.commit()
    conn.close()
    
    print("\n" + "=" * 60)
    print(f"✓ SUCCESS: {inserted_count} products added!")
    print("=" * 60)
    print("\nProduct Summary:")
    print(f"  • Gardening: 4 products")
    print(f"  • Electronics: 2 products")
    print(f"  • Sports: 1 product")
    print(f"  • Beauty: 1 product")
    print(f"\nTotal Value: ₹{sum(p['price'] * p['stock'] for p in demo_products):,}")
    print("\nNext steps:")
    print("  1. Run: python app.py")
    print("  2. Login: manish@cloutship.com / password123")
    print("  3. Visit: http://localhost:5000/creator")
    print("=" * 60)

if __name__ == '__main__':
    add_demo_products()
