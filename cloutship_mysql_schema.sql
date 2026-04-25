-- Run this file in your cPanel phpMyAdmin to initialize the MySQL database

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'creator',
    business_name VARCHAR(255),
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL,
    vendor_id INT,
    category VARCHAR(100),
    image_url TEXT,
    images TEXT,
    stock INT DEFAULT 0,
    cost_price DECIMAL(10, 2) DEFAULT 0,
    dd_code VARCHAR(100),
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    vendor_id INT,
    customer_name VARCHAR(255),
    customer_email VARCHAR(255),
    total_amount DECIMAL(10, 2),
    status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS vendor_wallet (
    id INT AUTO_INCREMENT PRIMARY KEY,
    vendor_id INT NOT NULL,
    balance DECIMAL(10, 2) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS shopify_stores (
    id INT AUTO_INCREMENT PRIMARY KEY,
    creator_id INT NOT NULL,
    shop_domain VARCHAR(255) NOT NULL,
    access_token TEXT NOT NULL,
    shop_name VARCHAR(255),
    is_connected TINYINT DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (creator_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS shopify_orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    creator_id INT NOT NULL,
    vendor_id INT,
    shopify_order_id VARCHAR(255) NOT NULL,
    order_number VARCHAR(100),
    customer_name VARCHAR(255),
    customer_email VARCHAR(255),
    total_price DECIMAL(10, 2),
    currency VARCHAR(10) DEFAULT 'USD',
    product_id INT,
    product_name VARCHAR(255),
    dd_code VARCHAR(100),
    status VARCHAR(50) DEFAULT 'pending',
    fulfillment_status VARCHAR(100),
    line_items TEXT,
    order_data TEXT,
    created_at TIMESTAMP NULL DEFAULT NULL,
    synced_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    tracking_id VARCHAR(255),
    courier_name VARCHAR(255),
    shipped_at TIMESTAMP NULL DEFAULT NULL,
    delivered_at TIMESTAMP NULL DEFAULT NULL,
    platform_price DECIMAL(10, 2),
    selling_price DECIMAL(10, 2),
    vendor_margin DECIMAL(10, 2)
);

CREATE TABLE IF NOT EXISTS order_timeline (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    status VARCHAR(100),
    message TEXT,
    created_by VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES shopify_orders(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS shopify_pushed_products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    creator_id INT NOT NULL,
    vendor_id INT,
    local_product_id INT,
    product_title VARCHAR(255) NOT NULL,
    product_price DECIMAL(10, 2),
    product_description TEXT,
    shopify_product_id VARCHAR(255),
    dd_code VARCHAR(100),
    pushed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
