import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'crm.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create Customers Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            mobile TEXT NOT NULL,
            category TEXT NOT NULL,
            is_premium BOOLEAN DEFAULT 0,
            subscription_active BOOLEAN DEFAULT 1,
            amount_paid REAL DEFAULT 0.0,
            subscription_start TEXT,
            last_message_sent TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create Settings Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')
    
    # Create Templates Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL
        )
    ''')
    
    # Create Feedback Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            notes TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE CASCADE
        )
    ''')
    
    # Create Leads Table for Marketing Campaigns
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            mobile TEXT NOT NULL,
            category TEXT NOT NULL,
            status TEXT DEFAULT 'Lead',
            last_contacted TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    
    # Initialize settings if empty
    cursor.execute("SELECT COUNT(*) FROM settings")
    if cursor.fetchone()[0] == 0:
        cursor.executemany("INSERT INTO settings (key, value) VALUES (?, ?)", [
            ('evolution_api_url', ''),
            ('evolution_api_key', ''),
            ('evolution_instance_name', 'HamarAI_CRM'),
            ('whatsapp_delay', '1200')
        ])
        conn.commit()
        
    # Initialize templates if empty
    cursor.execute("SELECT COUNT(*) FROM templates")
    if cursor.fetchone()[0] == 0:
        cursor.executemany("INSERT INTO templates (title, content) VALUES (?, ?)", [
            ('Daily Greeting', 'Hello {name},\n\nHope you are doing great! This is a quick daily check-in regarding your AI Agent service. Let us know if you need any adjustments.\n\nBest,\nTeam Hamar AI'),
            ('Review Request', 'Hello {name},\n\nWe hope our AI Agent has been driving amazing value for your business. Could you please take a minute to share your feedback or review with us?\n\nIt helps us improve a lot!\n\nBest regards,\nHamar AI'),
            ('Payment Reminder', 'Dear {name},\n\nThis is a friendly reminder that your subscription payment is due soon. To ensure uninterrupted service from your AI Agent, please complete the payment.\n\nThank you for choosing Hamar AI!')
        ])
        conn.commit()
        
    # Initialize mock feedback if empty
    cursor.execute("SELECT COUNT(*) FROM feedback")
    if cursor.fetchone()[0] == 0:
        cursor.executemany("INSERT INTO feedback (customer_id, notes) VALUES (?, ?)", [
            (1, 'Aarav requested a minor prompt adjustment for their lead generation AI Agent. System updated successfully.'),
            (3, 'Vihaan reported highly successful shop automation workflows. Customer is extremely satisfied with Hamar AI services.'),
            (7, 'Saisha wants to connect a new product inventory webhook to the E-Commerce Bot. Scheduled call.')
        ])
        conn.commit()
        
    # Check if customers table is empty, then seed mock data
    cursor.execute("SELECT COUNT(*) FROM customers")
    if cursor.fetchone()[0] == 0:
        seed_mock_data(conn)
        
    # Check if leads table is empty, then seed mock leads
    cursor.execute("SELECT COUNT(*) FROM leads")
    if cursor.fetchone()[0] == 0:
        seed_mock_leads(conn)
        
    conn.close()

def seed_mock_leads(conn):
    cursor = conn.cursor()
    mock_leads = [
        ('Rohan Dixit', '919876543220', 'Real Estate', 'Lead'),
        ('Sneha Paul', '919876543221', 'Shop Automation', 'Lead'),
        ('Vikram Malhotra', '919876543222', 'Legal Agent', 'Contacted'),
        ('Pooja Singhal', '919876543223', 'E-Commerce Bot', 'Lead'),
        ('Amit Trivedi', '919876543224', 'Health & Wellness', 'Converted')
    ]
    cursor.executemany('''
        INSERT INTO leads (name, mobile, category, status)
        VALUES (?, ?, ?, ?)
    ''', mock_leads)
    conn.commit()

def seed_mock_data(conn):
    cursor = conn.cursor()
    mock_customers = [
        ('Aarav Mehta', '919876543210', 'Real Estate', 1, 1, 15000.00, '2026-05-01'),
        ('Ananya Sharma', '919876543211', 'Real Estate', 0, 1, 8000.00, '2026-05-10'),
        ('Vihaan Gupta', '919876543212', 'Shop Automation', 1, 1, 12500.00, '2026-04-15'),
        ('Diya Patel', '919876543213', 'Shop Automation', 0, 0, 4500.00, '2026-03-20'),
        ('Kabir Singh', '919876543214', 'Legal Agent', 0, 1, 9500.00, '2026-05-05'),
        ('Ishaan Verma', '919876543215', 'E-Commerce Bot', 1, 1, 20000.00, '2026-05-12'),
        ('Saisha Rao', '919876543216', 'E-Commerce Bot', 1, 1, 18500.00, '2026-05-18'),
        ('Aditya Joshi', '919876543217', 'Health & Wellness', 0, 1, 6000.00, '2026-05-22'),
        ('Kiara Nair', '919876543218', 'Health & Wellness', 0, 0, 3000.00, '2026-04-01'),
        ('Arjun Kapoor', '919876543219', 'Legal Agent', 1, 0, 11000.00, '2026-04-10')
    ]
    cursor.executemany('''
        INSERT INTO customers (name, mobile, category, is_premium, subscription_active, amount_paid, subscription_start)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', mock_customers)
    conn.commit()

# Customer CRUD operations
def add_customer(name, mobile, category, is_premium=0, subscription_active=1, amount_paid=0.0, subscription_start=None):
    if not subscription_start:
        subscription_start = datetime.now().strftime('%Y-%m-%d')
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO customers (name, mobile, category, is_premium, subscription_active, amount_paid, subscription_start)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (name, mobile, category, int(is_premium), int(subscription_active), float(amount_paid), subscription_start))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def get_customers(category=None, search=None, is_premium=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    query = "SELECT * FROM customers WHERE 1=1"
    params = []
    
    if category and category != 'All':
        query += " AND category = ?"
        params.append(category)
        
    if search:
        query += " AND (name LIKE ? OR mobile LIKE ?)"
        search_param = f"%{search}%"
        params.extend([search_param, search_param])
        
    if is_premium is not None:
        query += " AND is_premium = ?"
        params.append(int(is_premium))
        
    query += " ORDER BY id DESC"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_customer(customer_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM customers WHERE id = ?", (customer_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def update_customer(customer_id, name, mobile, category, is_premium, subscription_active, amount_paid, subscription_start=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if subscription_start:
        cursor.execute('''
            UPDATE customers
            SET name = ?, mobile = ?, category = ?, is_premium = ?, subscription_active = ?, amount_paid = ?, subscription_start = ?
            WHERE id = ?
        ''', (name, mobile, category, int(is_premium), int(subscription_active), float(amount_paid), subscription_start, customer_id))
    else:
        cursor.execute('''
            UPDATE customers
            SET name = ?, mobile = ?, category = ?, is_premium = ?, subscription_active = ?, amount_paid = ?
            WHERE id = ?
        ''', (name, mobile, category, int(is_premium), int(subscription_active), float(amount_paid), customer_id))
        
    conn.commit()
    conn.close()

def delete_customer(customer_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
    conn.commit()
    conn.close()

def toggle_premium(customer_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE customers SET is_premium = CASE WHEN is_premium = 1 THEN 0 ELSE 1 END WHERE id = ?", (customer_id,))
    conn.commit()
    
    # Return updated state
    cursor.execute("SELECT is_premium FROM customers WHERE id = ?", (customer_id,))
    is_premium = cursor.fetchone()[0]
    conn.close()
    return bool(is_premium)

def toggle_subscription(customer_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE customers SET subscription_active = CASE WHEN subscription_active = 1 THEN 0 ELSE 1 END WHERE id = ?", (customer_id,))
    conn.commit()
    
    # Return updated state
    cursor.execute("SELECT subscription_active FROM customers WHERE id = ?", (customer_id,))
    sub_active = cursor.fetchone()[0]
    conn.close()
    return bool(sub_active)

def update_last_message_sent(customer_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute("UPDATE customers SET last_message_sent = ? WHERE id = ?", (now_str, customer_id))
    conn.commit()
    conn.close()

def update_billing(customer_id, new_amount, change_type='add'):
    conn = get_db_connection()
    cursor = conn.cursor()
    if change_type == 'add':
        cursor.execute("UPDATE customers SET amount_paid = amount_paid + ? WHERE id = ?", (float(new_amount), customer_id))
    else:
        cursor.execute("UPDATE customers SET amount_paid = ? WHERE id = ?", (float(new_amount), customer_id))
    conn.commit()
    conn.close()

# Category retrieval
def get_categories():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT category FROM customers ORDER BY category ASC")
    rows = cursor.fetchall()
    conn.close()
    return [row['category'] for row in rows if row['category']]

def get_lead_categories():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT category FROM leads ORDER BY category ASC")
    rows = cursor.fetchall()
    conn.close()
    return [row['category'] for row in rows if row['category']]

# Analytics functions
def get_analytics_summary():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    summary = {}
    
    # Total Clients
    cursor.execute("SELECT COUNT(*) FROM customers")
    summary['total_clients'] = cursor.fetchone()[0]
    
    # Premium Clients
    cursor.execute("SELECT COUNT(*) FROM customers WHERE is_premium = 1")
    summary['premium_clients'] = cursor.fetchone()[0]
    
    # Active Subscriptions
    cursor.execute("SELECT COUNT(*) FROM customers WHERE subscription_active = 1")
    summary['active_subscriptions'] = cursor.fetchone()[0]
    
    # Total Revenue
    cursor.execute("SELECT SUM(amount_paid) FROM customers")
    revenue = cursor.fetchone()[0]
    summary['total_revenue'] = revenue if revenue else 0.0
    
    # Category distribution
    cursor.execute("SELECT category, COUNT(*) as count, SUM(amount_paid) as revenue FROM customers GROUP BY category ORDER BY count DESC")
    category_rows = cursor.fetchall()
    summary['categories'] = [
        {'name': row['category'], 'count': row['count'], 'revenue': row['revenue'] if row['revenue'] else 0.0} 
        for row in category_rows
    ]
    
    # Subscription ratio
    cursor.execute("SELECT subscription_active, COUNT(*) as count FROM customers GROUP BY subscription_active")
    sub_rows = cursor.fetchall()
    summary['subscription_ratio'] = {
        'active': next((row['count'] for row in sub_rows if row['subscription_active'] == 1), 0),
        'inactive': next((row['count'] for row in sub_rows if row['subscription_active'] == 0), 0)
    }
    
    # Premium vs Standard ratios
    cursor.execute("SELECT is_premium, COUNT(*) as count FROM customers GROUP BY is_premium")
    prem_rows = cursor.fetchall()
    summary['premium_ratio'] = {
        'premium': next((row['count'] for row in prem_rows if row['is_premium'] == 1), 0),
        'standard': next((row['count'] for row in prem_rows if row['is_premium'] == 0), 0)
    }
    
    # Monthly growth simulation / raw history
    # For visuals, generate aggregated revenue by subscription start month
    cursor.execute('''
        SELECT substr(subscription_start, 1, 7) as month, SUM(amount_paid) as revenue, COUNT(*) as count 
        FROM customers 
        GROUP BY month 
        ORDER BY month ASC
    ''')
    history_rows = cursor.fetchall()
    summary['revenue_history'] = [
        {'month': row['month'] if row['month'] else datetime.now().strftime('%Y-%m'), 'revenue': row['revenue'] if row['revenue'] else 0.0, 'count': row['count']}
        for row in history_rows
    ]
    
    conn.close()
    return summary

# Settings CRUD
def get_settings():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM settings")
    rows = cursor.fetchall()
    conn.close()
    return {row['key']: row['value'] for row in rows}

def update_settings(settings_dict):
    conn = get_db_connection()
    cursor = conn.cursor()
    for key, value in settings_dict.items():
        cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()

# Templates CRUD
def get_templates():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM templates ORDER BY id ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_template(template_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM templates WHERE id = ?", (template_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def add_template(title, content):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO templates (title, content) VALUES (?, ?)", (title, content))
    conn.commit()
    conn.close()

def delete_template(template_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM templates WHERE id = ?", (template_id,))
    conn.commit()
    conn.close()

# Feedback CRUD
def add_feedback(customer_id, notes):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO feedback (customer_id, notes) VALUES (?, ?)", (int(customer_id), notes))
    conn.commit()
    conn.close()

def get_feedback_logs():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT f.*, c.name as customer_name 
        FROM feedback f
        JOIN customers c ON f.customer_id = c.id
        ORDER BY f.id DESC
    ''')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# --- MARKETING LEADS OPERATIONS ---
def add_lead(name, mobile, category, status='Lead'):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO leads (name, mobile, category, status)
        VALUES (?, ?, ?, ?)
    ''', (name, mobile, category, status))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def get_leads(category=None, search=None, status=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    query = "SELECT * FROM leads WHERE 1=1"
    params = []
    
    if category and category != 'All':
        query += " AND category = ?"
        params.append(category)
        
    if search:
        query += " AND (name LIKE ? OR mobile LIKE ?)"
        search_param = f"%{search}%"
        params.extend([search_param, search_param])
        
    if status and status != 'All':
        query += " AND status = ?"
        params.append(status)
        
    query += " ORDER BY id DESC"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_lead(lead_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def update_lead(lead_id, name, mobile, category, status):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE leads
        SET name = ?, mobile = ?, category = ?, status = ?
        WHERE id = ?
    ''', (name, mobile, category, status, lead_id))
    conn.commit()
    conn.close()

def delete_lead(lead_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM leads WHERE id = ?", (lead_id,))
    conn.commit()
    conn.close()

def delete_leads_bulk(lead_ids):
    if not lead_ids:
        return
    conn = get_db_connection()
    cursor = conn.cursor()
    placeholders = ','.join('?' for _ in lead_ids)
    cursor.execute(f"DELETE FROM leads WHERE id IN ({placeholders})", lead_ids)
    conn.commit()
    conn.close()

def update_lead_last_contacted(lead_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute("UPDATE leads SET last_contacted = ?, status = 'Contacted' WHERE id = ?", (now_str, lead_id))
    conn.commit()
    conn.close()

def convert_lead_to_customer(lead_id, amount_paid=0.0):
    lead = get_lead(lead_id)
    if not lead:
        return None
        
    # 1. Add to customers table
    cust_id = add_customer(
        name=lead['name'],
        mobile=lead['mobile'],
        category=lead['category'],
        is_premium=0,
        subscription_active=1,
        amount_paid=amount_paid
    )
    
    # 2. Mark lead as Converted
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE leads SET status = 'Converted' WHERE id = ?", (lead_id,))
    conn.commit()
    conn.close()
    
    return cust_id

def get_leads_analytics():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    summary = {}
    
    cursor.execute("SELECT COUNT(*) FROM leads")
    summary['total_leads'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM leads WHERE status = 'Lead'")
    summary['new_leads'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM leads WHERE status = 'Contacted'")
    summary['contacted_leads'] = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM leads WHERE status = 'Converted'")
    summary['converted_leads'] = cursor.fetchone()[0]
    
    conn.close()
    return summary
