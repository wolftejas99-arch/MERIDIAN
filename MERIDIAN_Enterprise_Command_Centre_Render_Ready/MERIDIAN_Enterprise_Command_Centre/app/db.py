import sqlite3
from app.config import DB_PATH

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS employees(
          id INTEGER PRIMARY KEY AUTOINCREMENT, employee_code TEXT UNIQUE NOT NULL,
          name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
          role TEXT NOT NULL CHECK(role IN ('ADMIN','MANAGER','EMPLOYEE')),
          department TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1,
          created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS vendors(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, contact_email TEXT,
          category TEXT, status TEXT NOT NULL DEFAULT 'Active', risk TEXT DEFAULT 'Low',
          notes TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS budgets(
          id INTEGER PRIMARY KEY AUTOINCREMENT, department TEXT NOT NULL, quarter TEXT NOT NULL,
          allocated REAL NOT NULL DEFAULT 0, consumed REAL NOT NULL DEFAULT 0,
          UNIQUE(department,quarter));
        CREATE TABLE IF NOT EXISTS requests(
          id INTEGER PRIMARY KEY AUTOINCREMENT, employee_id INTEGER NOT NULL REFERENCES employees(id),
          title TEXT NOT NULL, category TEXT NOT NULL, description TEXT, quantity INTEGER NOT NULL,
          estimated_price REAL NOT NULL, vendor_id INTEGER REFERENCES vendors(id),
          justification TEXT NOT NULL, priority TEXT NOT NULL, delivery_date TEXT,
          status TEXT NOT NULL DEFAULT 'Draft', created_at TEXT DEFAULT CURRENT_TIMESTAMP,
          updated_at TEXT DEFAULT CURRENT_TIMESTAMP, attachment TEXT);
        CREATE TABLE IF NOT EXISTS approvals(
          id INTEGER PRIMARY KEY AUTOINCREMENT, request_id INTEGER NOT NULL REFERENCES requests(id),
          approver_id INTEGER NOT NULL REFERENCES employees(id), decision TEXT NOT NULL,
          reason TEXT, previous_status TEXT, new_status TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS activity(
          id INTEGER PRIMARY KEY AUTOINCREMENT, actor_id INTEGER REFERENCES employees(id),
          action TEXT NOT NULL, details TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS policies(
          id INTEGER PRIMARY KEY, title TEXT NOT NULL, category TEXT, description TEXT,
          effective_date TEXT, status TEXT DEFAULT 'Active', approval_requirement TEXT);
        CREATE TABLE IF NOT EXISTS sessions(
          token TEXT PRIMARY KEY, employee_id INTEGER NOT NULL REFERENCES employees(id),
          csrf TEXT NOT NULL, expires_at TEXT NOT NULL);
        """)
