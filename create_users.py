#!/usr/bin/env python3
"""
Create test users for CloutShip
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'cloutship.db')

def create_users():
    print("[1] Creating test users...")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check if users table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    if not cursor.fetchone():
        print("   Creating users table...")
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
    
    # Users to create
    users = [
        ('Manish', 'manish@cloutship.com', 'password123', 'creator'),
        ('ABC Tools', 'abctools@vendor.com', 'password123', 'vendor'),
        ('Admin', 'admin@cloutship.com', 'password123', 'admin'),
    ]
    
    for name, email, password, role in users:
        try:
            cursor.execute('''
                INSERT INTO users (name, email, password, role)
                VALUES (?, ?, ?, ?)
            ''', (name, email, password, role))
            print(f"   Created: {email} ({role})")
        except sqlite3.IntegrityError:
            print(f"   Already exists: {email}")
    
    conn.commit()
    
    # Show all users
    print("\n[2] Current users in database:")
    cursor.execute('SELECT id, name, email, role FROM users')
    for user in cursor.fetchall():
        print(f"   {user[0]}. {user[1]} - {user[2]} ({user[3]})")
    
    conn.close()
    print("\n[DONE] All users created!")
    print("\nLogin credentials:")
    print("  Creator: manish@cloutship.com / password123")
    print("  Vendor:  abctools@vendor.com / password123")
    print("  Admin:   admin@cloutship.com / password123")

if __name__ == '__main__':
    create_users()