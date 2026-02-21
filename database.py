import sqlite3
from datetime import datetime
from config import DATABASE_PATH

def get_connection():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with tables"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER UNIQUE NOT NULL,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            balance REAL DEFAULT 0,
            joined_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_game_at DATETIME
        )
    ''')
    
    # Products table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            stock INTEGER DEFAULT 0,
            is_active BOOLEAN DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Product items (actual items/codes to deliver)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS product_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            item_data TEXT NOT NULL,
            is_sold BOOLEAN DEFAULT 0,
            sold_to_user_id INTEGER,
            sold_at DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    # Orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_item_id INTEGER,
            quantity INTEGER DEFAULT 1,
            total_price REAL NOT NULL,
            status TEXT DEFAULT 'pending',
            item_data TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            completed_at DATETIME,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    # Deposits table (for tracking user deposits)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS deposits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            transaction_code TEXT UNIQUE,
            transaction_desc TEXT,
            status TEXT DEFAULT 'pending',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            confirmed_at DATETIME,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Game history table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS game_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            dice_results TEXT NOT NULL,
            is_winner BOOLEAN DEFAULT 0,
            prize_product_id INTEGER,
            played_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Transactions log (for tracking all bank transactions)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transaction_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id TEXT UNIQUE,
            description TEXT,
            amount REAL,
            credit_debit TEXT,
            booking_date TEXT,
            processed BOOLEAN DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Dealer prices table (custom prices for dealers)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS dealer_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER,
            username TEXT,
            product_id INTEGER,
            custom_price REAL NOT NULL,
            note TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    # API Logs table (for monitoring API status)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS api_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            log_type TEXT,
            message TEXT,
            details TEXT,
            transaction_count INTEGER DEFAULT 0
        )
    ''')
    
    # Balance adjustments table (admin manual adjustments)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS balance_adjustments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            telegram_id INTEGER,
            amount REAL,
            reason TEXT,
            admin_note TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✓ Database initialized")

# User functions
def get_user(telegram_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def create_user(telegram_id, username=None, first_name=None, last_name=None):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO users (telegram_id, username, first_name, last_name)
            VALUES (?, ?, ?, ?)
        ''', (telegram_id, username, first_name, last_name))
        conn.commit()
        user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        # User already exists
        cursor.execute("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,))
        user_id = cursor.fetchone()[0]
    conn.close()
    return user_id

def update_user_balance(telegram_id, amount):
    """Add amount to user balance (can be negative)"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE users SET balance = balance + ? WHERE telegram_id = ?
    ''', (amount, telegram_id))
    conn.commit()
    conn.close()

def get_user_balance(telegram_id):
    user = get_user(telegram_id)
    return user['balance'] if user else 0

def get_all_users():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users ORDER BY joined_at DESC")
    users = cursor.fetchall()
    conn.close()
    return [dict(u) for u in users]

# Product functions
def get_products(active_only=True):
    conn = get_connection()
    cursor = conn.cursor()
    if active_only:
        cursor.execute('''
            SELECT p.*, 
                   (SELECT COUNT(*) FROM product_items pi WHERE pi.product_id = p.id AND pi.is_sold = 0) as available_stock
            FROM products p 
            WHERE p.is_active = 1
            ORDER BY p.created_at DESC
        ''')
    else:
        cursor.execute('''
            SELECT p.*, 
                   (SELECT COUNT(*) FROM product_items pi WHERE pi.product_id = p.id AND pi.is_sold = 0) as available_stock
            FROM products p 
            ORDER BY p.created_at DESC
        ''')
    products = cursor.fetchall()
    conn.close()
    return [dict(p) for p in products]

def get_product(product_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT p.*, 
               (SELECT COUNT(*) FROM product_items pi WHERE pi.product_id = p.id AND pi.is_sold = 0) as available_stock
        FROM products p 
        WHERE p.id = ?
    ''', (product_id,))
    product = cursor.fetchone()
    conn.close()
    return dict(product) if product else None

def create_product(name, description, price, stock=0):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO products (name, description, price, stock)
        VALUES (?, ?, ?, ?)
    ''', (name, description, price, stock))
    conn.commit()
    product_id = cursor.lastrowid
    conn.close()
    return product_id

def update_product(product_id, name=None, description=None, price=None, is_active=None):
    conn = get_connection()
    cursor = conn.cursor()
    updates = []
    values = []
    if name is not None:
        updates.append("name = ?")
        values.append(name)
    if description is not None:
        updates.append("description = ?")
        values.append(description)
    if price is not None:
        updates.append("price = ?")
        values.append(price)
    if is_active is not None:
        updates.append("is_active = ?")
        values.append(is_active)
    
    if updates:
        values.append(product_id)
        cursor.execute(f"UPDATE products SET {', '.join(updates)} WHERE id = ?", values)
        conn.commit()
    conn.close()

def delete_product(product_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM product_items WHERE product_id = ?", (product_id,))
    cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()

# Product items functions
def add_product_item(product_id, item_data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO product_items (product_id, item_data)
        VALUES (?, ?)
    ''', (product_id, item_data))
    conn.commit()
    item_id = cursor.lastrowid
    conn.close()
    return item_id

def get_available_product_item(product_id):
    """Get one available item for a product"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM product_items 
        WHERE product_id = ? AND is_sold = 0
        ORDER BY created_at ASC
        LIMIT 1
    ''', (product_id,))
    item = cursor.fetchone()
    conn.close()
    return dict(item) if item else None

def mark_item_sold(item_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE product_items 
        SET is_sold = 1, sold_to_user_id = ?, sold_at = ?
        WHERE id = ?
    ''', (user_id, datetime.now(), item_id))
    conn.commit()
    conn.close()

# Order functions
def create_order(user_id, product_id, total_price, product_item_id=None, item_data=None, status='pending'):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO orders (user_id, product_id, product_item_id, total_price, item_data, status)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, product_id, product_item_id, total_price, item_data, status))
    conn.commit()
    order_id = cursor.lastrowid
    conn.close()
    return order_id

def get_user_orders(telegram_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT o.*, p.name as product_name 
        FROM orders o 
        JOIN users u ON o.user_id = u.id
        JOIN products p ON o.product_id = p.id
        WHERE u.telegram_id = ?
        ORDER BY o.created_at DESC
    ''', (telegram_id,))
    orders = cursor.fetchall()
    conn.close()
    return [dict(o) for o in orders]

def get_all_orders():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT o.*, p.name as product_name, u.username, u.first_name, u.telegram_id
        FROM orders o 
        JOIN users u ON o.user_id = u.id
        JOIN products p ON o.product_id = p.id
        ORDER BY o.created_at DESC
    ''')
    orders = cursor.fetchall()
    conn.close()
    return [dict(o) for o in orders]

def update_order_status(order_id, status):
    conn = get_connection()
    cursor = conn.cursor()
    if status == 'completed':
        cursor.execute("UPDATE orders SET status = ?, completed_at = ? WHERE id = ?", 
                      (status, datetime.now(), order_id))
    else:
        cursor.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    conn.commit()
    conn.close()

# Deposit functions
def create_deposit(user_id, amount, transaction_code):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO deposits (user_id, amount, transaction_code)
            VALUES (?, ?, ?)
        ''', (user_id, amount, transaction_code))
        conn.commit()
        deposit_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        deposit_id = None
    conn.close()
    return deposit_id

def get_pending_deposits():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT d.*, u.telegram_id, u.username, u.first_name
        FROM deposits d
        JOIN users u ON d.user_id = u.id
        WHERE d.status = 'pending'
        ORDER BY d.created_at DESC
    ''')
    deposits = cursor.fetchall()
    conn.close()
    return [dict(d) for d in deposits]

def confirm_deposit(deposit_id, transaction_desc=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE deposits 
        SET status = 'confirmed', confirmed_at = ?, transaction_desc = ?
        WHERE id = ?
    ''', (datetime.now(), transaction_desc, deposit_id))
    conn.commit()
    conn.close()

# Transaction log functions
def log_transaction(transaction_id, description, amount, credit_debit, booking_date):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO transaction_log (transaction_id, description, amount, credit_debit, booking_date)
            VALUES (?, ?, ?, ?, ?)
        ''', (transaction_id, description, amount, credit_debit, booking_date))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def is_transaction_processed(transaction_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT processed FROM transaction_log WHERE transaction_id = ?", (transaction_id,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def mark_transaction_processed(transaction_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE transaction_log SET processed = 1 WHERE transaction_id = ?", (transaction_id,))
    conn.commit()
    conn.close()

# Game functions
def get_last_game_time(telegram_id):
    user = get_user(telegram_id)
    return user['last_game_at'] if user else None

def update_last_game_time(telegram_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET last_game_at = ? WHERE telegram_id = ?", 
                  (datetime.now(), telegram_id))
    conn.commit()
    conn.close()

def log_game(user_id, dice_results, is_winner, prize_product_id=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO game_history (user_id, dice_results, is_winner, prize_product_id)
        VALUES (?, ?, ?, ?)
    ''', (user_id, dice_results, is_winner, prize_product_id))
    conn.commit()
    conn.close()

# Get user by telegram_id for internal use
def get_user_id(telegram_id):
    user = get_user(telegram_id)
    return user['id'] if user else None

# ============= INVENTORY FUNCTIONS =============

def get_product_items(product_id, include_sold=False):
    """Get all items for a product"""
    conn = get_connection()
    cursor = conn.cursor()
    if include_sold:
        cursor.execute('''
            SELECT pi.*, p.name as product_name, u.username as buyer_username, u.telegram_id as buyer_telegram_id
            FROM product_items pi
            LEFT JOIN products p ON pi.product_id = p.id
            LEFT JOIN users u ON pi.sold_to_user_id = u.id
            WHERE pi.product_id = ?
            ORDER BY pi.is_sold ASC, pi.created_at DESC
        ''', (product_id,))
    else:
        cursor.execute('''
            SELECT pi.*, p.name as product_name
            FROM product_items pi
            LEFT JOIN products p ON pi.product_id = p.id
            WHERE pi.product_id = ? AND pi.is_sold = 0
            ORDER BY pi.created_at DESC
        ''', (product_id,))
    items = cursor.fetchall()
    conn.close()
    return [dict(i) for i in items]

def get_all_inventory():
    """Get all items with product info and buyer info"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT pi.*, p.name as product_name, p.price as product_price,
               u.username as buyer_username, u.telegram_id as buyer_telegram_id, u.first_name as buyer_name
        FROM product_items pi
        LEFT JOIN products p ON pi.product_id = p.id
        LEFT JOIN users u ON pi.sold_to_user_id = u.id
        ORDER BY pi.is_sold ASC, pi.sold_at DESC, pi.created_at DESC
    ''')
    items = cursor.fetchall()
    conn.close()
    return [dict(i) for i in items]

def get_available_product_items(product_id, quantity):
    """Get multiple available items for bulk purchase"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM product_items 
        WHERE product_id = ? AND is_sold = 0
        ORDER BY created_at ASC
        LIMIT ?
    ''', (product_id, quantity))
    items = cursor.fetchall()
    conn.close()
    return [dict(i) for i in items]

# ============= DEALER PRICING FUNCTIONS =============

def get_dealer_price(telegram_id, username, product_id):
    """Get custom price for a dealer on a specific product"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # First try exact product match by telegram_id
    cursor.execute('''
        SELECT custom_price FROM dealer_prices 
        WHERE telegram_id = ? AND product_id = ?
    ''', (telegram_id, product_id))
    result = cursor.fetchone()
    
    if not result and username:
        # Try by username (without @)
        clean_username = username.lstrip('@').lower()
        cursor.execute('''
            SELECT custom_price FROM dealer_prices 
            WHERE LOWER(REPLACE(username, '@', '')) = ? AND product_id = ?
        ''', (clean_username, product_id))
        result = cursor.fetchone()
    
    if not result:
        # Try match where product_id is NULL (applies to all products)
        cursor.execute('''
            SELECT custom_price FROM dealer_prices 
            WHERE telegram_id = ? AND product_id IS NULL
        ''', (telegram_id,))
        result = cursor.fetchone()
    
    if not result and username:
        clean_username = username.lstrip('@').lower()
        cursor.execute('''
            SELECT custom_price FROM dealer_prices 
            WHERE LOWER(REPLACE(username, '@', '')) = ? AND product_id IS NULL
        ''', (clean_username,))
        result = cursor.fetchone()
    
    conn.close()
    return result['custom_price'] if result else None

def add_dealer_price(telegram_id=None, username=None, product_id=None, custom_price=0, note=None):
    """Add or update dealer price"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if exists
    if telegram_id:
        cursor.execute('''
            SELECT id FROM dealer_prices 
            WHERE telegram_id = ? AND (product_id = ? OR (? IS NULL AND product_id IS NULL))
        ''', (telegram_id, product_id, product_id))
    else:
        cursor.execute('''
            SELECT id FROM dealer_prices 
            WHERE username = ? AND (product_id = ? OR (? IS NULL AND product_id IS NULL))
        ''', (username, product_id, product_id))
    
    existing = cursor.fetchone()
    
    if existing:
        cursor.execute('''
            UPDATE dealer_prices 
            SET custom_price = ?, note = ?
            WHERE id = ?
        ''', (custom_price, note, existing['id']))
    else:
        cursor.execute('''
            INSERT INTO dealer_prices (telegram_id, username, product_id, custom_price, note)
            VALUES (?, ?, ?, ?, ?)
        ''', (telegram_id, username, product_id, custom_price, note))
    
    conn.commit()
    dealer_id = existing['id'] if existing else cursor.lastrowid
    conn.close()
    return dealer_id

def get_all_dealer_prices():
    """Get all dealer price configurations"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT dp.*, p.name as product_name
        FROM dealer_prices dp
        LEFT JOIN products p ON dp.product_id = p.id
        ORDER BY dp.created_at DESC
    ''')
    prices = cursor.fetchall()
    conn.close()
    return [dict(p) for p in prices]

def delete_dealer_price(dealer_price_id):
    """Delete a dealer price configuration"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM dealer_prices WHERE id = ?", (dealer_price_id,))
    conn.commit()
    conn.close()

def is_dealer(telegram_id, username=None):
    """Check if user is a dealer with custom pricing"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id FROM dealer_prices WHERE telegram_id = ?
    ''', (telegram_id,))
    result = cursor.fetchone()
    
    if not result and username:
        clean_username = username.lstrip('@').lower()
        cursor.execute('''
            SELECT id FROM dealer_prices 
            WHERE LOWER(REPLACE(username, '@', '')) = ?
        ''', (clean_username,))
        result = cursor.fetchone()
    
    conn.close()
    return result is not None

# ============= API LOGGING FUNCTIONS =============

def log_api_event(log_type, message, details=None, transaction_count=0):
    """Log API event for monitoring"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO api_logs (log_type, message, details, transaction_count)
        VALUES (?, ?, ?, ?)
    ''', (log_type, message, details, transaction_count))
    conn.commit()
    conn.close()

def get_api_logs(limit=100, log_type=None):
    """Get API logs for admin panel"""
    conn = get_connection()
    cursor = conn.cursor()
    if log_type:
        cursor.execute('''
            SELECT * FROM api_logs 
            WHERE log_type = ?
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (log_type, limit))
    else:
        cursor.execute('''
            SELECT * FROM api_logs 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (limit,))
    logs = cursor.fetchall()
    conn.close()
    return [dict(l) for l in logs]

def get_last_api_check():
    """Get last API check status"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM api_logs 
        WHERE log_type IN ('check', 'success', 'error')
        ORDER BY timestamp DESC 
        LIMIT 1
    ''')
    result = cursor.fetchone()
    conn.close()
    return dict(result) if result else None

def get_api_stats():
    """Get API statistics for dashboard"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Total checks
    cursor.execute("SELECT COUNT(*) FROM api_logs WHERE log_type = 'check'")
    total_checks = cursor.fetchone()[0]
    
    # Total errors
    cursor.execute("SELECT COUNT(*) FROM api_logs WHERE log_type = 'error'")
    total_errors = cursor.fetchone()[0]
    
    # Total deposits processed
    cursor.execute("SELECT COUNT(*) FROM api_logs WHERE log_type = 'deposit'")
    total_deposits = cursor.fetchone()[0]
    
    conn.close()
    return {
        'total_checks': total_checks,
        'total_errors': total_errors,
        'total_deposits': total_deposits
    }

# ============= BALANCE ADJUSTMENT FUNCTIONS =============

def add_balance_adjustment(telegram_id, amount, reason, admin_note=None):
    """Add manual balance adjustment by admin"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get user_id
    cursor.execute("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,))
    user = cursor.fetchone()
    user_id = user[0] if user else None
    
    cursor.execute('''
        INSERT INTO balance_adjustments (user_id, telegram_id, amount, reason, admin_note)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, telegram_id, amount, reason, admin_note))
    
    # Update user balance
    cursor.execute('''
        UPDATE users SET balance = balance + ? WHERE telegram_id = ?
    ''', (amount, telegram_id))
    
    conn.commit()
    adjustment_id = cursor.lastrowid
    conn.close()
    return adjustment_id

def get_balance_adjustments(telegram_id=None, limit=100):
    """Get balance adjustment history"""
    conn = get_connection()
    cursor = conn.cursor()
    if telegram_id:
        cursor.execute('''
            SELECT ba.*, u.username, u.first_name
            FROM balance_adjustments ba
            LEFT JOIN users u ON ba.user_id = u.id
            WHERE ba.telegram_id = ?
            ORDER BY ba.created_at DESC
            LIMIT ?
        ''', (telegram_id, limit))
    else:
        cursor.execute('''
            SELECT ba.*, u.username, u.first_name
            FROM balance_adjustments ba
            LEFT JOIN users u ON ba.user_id = u.id
            ORDER BY ba.created_at DESC
            LIMIT ?
        ''', (limit,))
    adjustments = cursor.fetchall()
    conn.close()
    return [dict(a) for a in adjustments]

# ============= INVENTORY ITEM MANAGEMENT =============

def update_product_item(item_id, item_data):
    """Update product item data (only if not sold)"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE product_items 
        SET item_data = ?
        WHERE id = ? AND is_sold = 0
    ''', (item_data, item_id))
    rows_affected = cursor.rowcount
    conn.commit()
    conn.close()
    return rows_affected > 0

def delete_product_item(item_id):
    """Delete product item (only if not sold)"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        DELETE FROM product_items 
        WHERE id = ? AND is_sold = 0
    ''', (item_id,))
    rows_affected = cursor.rowcount
    conn.commit()
    conn.close()
    return rows_affected > 0

def get_product_item(item_id):
    """Get single product item by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT pi.*, p.name as product_name
        FROM product_items pi
        LEFT JOIN products p ON pi.product_id = p.id
        WHERE pi.id = ?
    ''', (item_id,))
    item = cursor.fetchone()
    conn.close()
    return dict(item) if item else None

# Initialize database on import
if __name__ == "__main__":
    init_db()
    
    # Add sample products
    sample_products = [
        ("ChatGPT Plus 1 tháng", "Tài khoản ChatGPT Plus sử dụng 1 tháng", 50000),
        ("Capcut Pro 7 ngày", "Capcut Pro bản quyền 7 ngày", 5000),
        ("Capcut Pro 14 ngày", "Capcut Pro bản quyền 14 ngày", 8000),
        ("Capcut Pro 28 ngày", "Capcut Pro bản quyền 28 ngày", 15000),
        ("Netflix 1 tháng", "Tài khoản Netflix Premium 1 tháng", 35000),
        ("Spotify Premium 1 tháng", "Tài khoản Spotify Premium 1 tháng", 15000),
        ("YouTube Premium 1 tháng", "YouTube Premium không quảng cáo 1 tháng", 25000),
        ("Canva Pro 1 tháng", "Tài khoản Canva Pro 1 tháng", 20000),
    ]
    
    for name, desc, price in sample_products:
        pid = create_product(name, desc, price)
        # Add some sample items
        for i in range(5):
            add_product_item(pid, f"SAMPLE-{name.replace(' ', '-').upper()}-{i+1}")
    
    print("✓ Sample products added")

