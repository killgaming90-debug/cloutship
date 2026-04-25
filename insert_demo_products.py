"""
Script to insert 100+ demo products into the database
Run: python insert_demo_products.py
"""

import sqlite3
import random
from datetime import datetime

# Database path
DB_PATH = 'cloutship.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def insert_demo_products():
    conn = get_db()
    cursor = conn.cursor()
    
    # Demo product templates
    categories = [
        ('Gardening', [
            ('Organic Potting Soil Mix', 'Premium quality organic potting soil for all plants', 299, 150),
            ('Garden Pruning Shears', 'Professional grade pruning shears for clean cuts', 599, 300),
            ('Plant Fertilizer 2kg', 'All-purpose plant food for healthy growth', 449, 220),
            ('Garden Hose 10m', 'Flexible garden hose with spray nozzle', 899, 450),
            ('Seed Starter Kit', 'Complete kit with 12 seed varieties', 349, 180),
            ('Garden Gloves Set', 'Durable protective gloves, pack of 3', 199, 100),
            ('Water Sprinkler', '360 degree rotating lawn sprinkler', 699, 350),
            ('Weed Control Fabric', 'Heavy duty weed barrier fabric 5x3m', 799, 400),
            ('Garden Tool Set 8pcs', 'Complete gardening tool kit', 1299, 650),
            ('Plant Support Stakes', 'Metal plant supports, pack of 10', 349, 180),
            ('Compost Bin Small', 'Indoor composting bin with filter', 899, 450),
            ('Garden Kneeler', 'Comfortable foam kneeling pad', 399, 200),
        ]),
        ('Home Decor', [
            ('Decorative Wall Clock', 'Modern minimalist wall clock 12 inch', 899, 450),
            ('LED Strip Lights 5m', 'RGB color changing LED strip', 599, 300),
            ('Aroma Diffuser', 'Ultrasonic essential oil diffuser', 799, 400),
            ('Photo Frame Set', 'Set of 5 decorative photo frames', 699, 350),
            ('Table Lamp Modern', 'Touch control bedside lamp', 1299, 650),
            ('Wall Stickers Floral', 'Removable 3D wall decals', 299, 150),
            ('Cushion Covers Set 4', 'Premium cotton cushion covers', 499, 250),
            ('Curtain Tiebacks', 'Magnetic curtain holders, set of 4', 399, 200),
            ('Mirror Decorative', 'Round wall mirror with frame', 1499, 750),
            ('Bookends Metal', 'Heavy duty bookends pair', 599, 300),
            ('Desk Organizer', 'Wooden desktop storage organizer', 899, 450),
            ('Coaster Set Marble', 'Marble coasters set of 6', 699, 350),
        ]),
        ('Kitchen', [
            ('Spice Rack 16 Jars', 'Rotating spice organizer', 999, 500),
            ('Cutting Board Set', 'Bamboo cutting boards, set of 3', 699, 350),
            ('Oil Dispenser', 'Glass oil bottle with pourer', 399, 200),
            ('Kitchen Towels Set', 'Cotton towels, pack of 5', 499, 250),
            ('Spoon Rest Silicone', 'Heat resistant spoon holder', 299, 150),
            ('Jar Labels Set', 'Waterproof jar labels 50pcs', 199, 100),
            ('Pot Holder Set', 'Silicone trivets, set of 4', 599, 300),
            ('Egg Separator', 'Stainless steel egg yolk separator', 249, 130),
            ('Garlic Press', 'Heavy duty garlic crusher', 449, 230),
            ('Oil Brush', 'Silicone basting brush set', 349, 180),
            ('Measuring Cups', 'Stainless steel measuring set', 599, 300),
            ('Can Opener', 'Manual can opener heavy duty', 499, 250),
        ]),
        ('Electronics', [
            ('Phone Stand Adjustable', 'Aluminum phone holder', 599, 300),
            ('Cable Organizer', 'Cable management clips 20pcs', 299, 150),
            ('Screen Cleaner', 'Electronics cleaning kit', 399, 200),
            ('Power Bank 10000mAh', 'Portable phone charger', 1499, 750),
            ('USB Hub 4 Port', 'USB 3.0 hub with cable', 799, 400),
            ('Phone Ring Holder', '360 degree rotating ring', 299, 150),
            ('Earphone Case', 'Silicone protective case', 199, 100),
            ('Charging Cable 3in1', 'Multi-device charging cable', 499, 250),
            ('Screen Protector', 'Tempered glass 2-pack', 399, 200),
            ('Camera Lens Kit', 'Phone camera lens set 3pcs', 999, 500),
            ('Bluetooth Tracker', 'Item finder with app', 1299, 650),
            ('Phone Wallet', 'Adhesive card holder', 299, 150),
        ]),
        ('Health', [
            ('Yoga Mat 6mm', 'Non-slip exercise mat', 899, 450),
            ('Resistance Bands Set', '5 level fitness bands', 699, 350),
            ('Foam Roller', 'Muscle massage roller', 799, 400),
            ('Jump Rope Counter', 'Digital counting jump rope', 599, 300),
            ('Hand Grip Strengthener', 'Adjustable grip trainer', 399, 200),
            ('Massage Ball Set', 'Myofascial release balls', 499, 250),
            ('Posture Corrector', 'Back posture brace', 999, 500),
            ('Ankle Weights 1kg', 'Adjustable leg weights pair', 799, 400),
            ('Exercise Sliders', 'Core sliders dual sided', 399, 200),
            ('Workout Gloves', 'Gym gloves with wrist support', 699, 350),
            ('Pedometer Watch', 'Step counter fitness tracker', 1299, 650),
            ('Stretch Strap', 'Yoga stretching strap', 349, 180),
        ]),
        ('Beauty', [
            ('Makeup Brush Set', '15 professional brushes', 1299, 650),
            ('Cosmetic Organizer', 'Acrylic makeup storage', 999, 500),
            ('Face Roller Jade', 'Natural jade stone roller', 799, 400),
            ('Makeup Remover Pads', 'Reusable cotton pads 16pcs', 499, 250),
            ('Eyelash Curler', 'Heated eyelash curler', 699, 350),
            ('Nail Dryer Lamp', 'UV LED nail lamp portable', 899, 450),
            ('Brow Stencil Kit', 'Eyebrow shaping stencils', 399, 200),
            ('Makeup Sponge Set', 'Beauty blenders 5pcs', 599, 300),
            ('Lip Balm Set', 'Organic lip balms 4 flavors', 499, 250),
            ('Hair Clips Set', 'Decorative hair clips 20pcs', 399, 200),
            ('Face Mask Brush', 'Silicone applicator set', 299, 150),
            ('Tweezer Set', 'Precision tweezers 3pcs', 499, 250),
        ]),
    ]
    
    # Image URLs for each category
    category_images = {
        'Gardening': 'https://images.unsplash.com/photo-1416879595882-3373a0480b5b',
        'Home Decor': 'https://images.unsplash.com/photo-1586023492125-27b2c045efd7',
        'Kitchen': 'https://images.unsplash.com/photo-1556909114-f6e7ad7d3136',
        'Electronics': 'https://images.unsplash.com/photo-1558618666-fcd25c85cd64',
        'Health': 'https://images.unsplash.com/photo-1517836357463-d25dfeac3438',
        'Beauty': 'https://images.unsplash.com/photo-1596462502278-27bfdc403348',
    }
    
    # Get first vendor id
    vendor = cursor.execute('SELECT id FROM users WHERE role = ? LIMIT 1', ['vendor']).fetchone()
    if not vendor:
        vendor = cursor.execute('SELECT id FROM users LIMIT 1').fetchone()
    
    if not vendor:
        print("❌ No vendor found. Please create a vendor user first.")
        return
    
    vendor_id = vendor['id']
    
    # Check existing products count
    existing = cursor.execute('SELECT COUNT(*) as count FROM products').fetchone()
    print(f"📊 Existing products: {existing['count']}")
    
    products_added = 0
    
    for category_name, products in categories:
        base_image = category_images.get(category_name, 'https://images.unsplash.com/photo-1558618666-fcd25c85cd64')
        
        for idx, (name, description, price, cost) in enumerate(products):
            try:
                # Generate unique image URL
                image_url = f"{base_image}?w=400&h=400&fit=crop&random={random.randint(1, 1000)}"
                
                cursor.execute('''
                    INSERT INTO products (
                        name, description, price, cost_price, category,
                        images, stock, status, vendor_id, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    name,
                    description,
                    price,
                    cost,
                    category_name,
                    image_url,
                    random.randint(50, 200),  # stock
                    'approved',
                    vendor_id,
                    datetime.now().isoformat()
                ))
                products_added += 1
                
            except sqlite3.IntegrityError as e:
                print(f"⚠️  Skipped {name}: {e}")
                continue
    
    conn.commit()
    conn.close()
    
    print(f"✅ Added {products_added} new products!")
    print(f"📦 Total products in database: {existing['count'] + products_added}")

if __name__ == '__main__':
    print("🚀 Inserting demo products...")
    insert_demo_products()
    print("\n🎉 Done! You can now view products at /creator/dashboard")
