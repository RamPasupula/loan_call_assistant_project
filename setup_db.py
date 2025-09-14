import sqlite3
import pandas as pd
import os
import logging

DB = "customers.db"
CSV_FILE = "data/customers.csv"

# -------------------------------------------------------------------
# Logging Setup
# -------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# -------------------------------------------------------------------
# SQL Schema
# -------------------------------------------------------------------
CREATE_SQL = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER , -- PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    state TEXT NOT NULL,
    timezone TEXT NOT NULL,         -- IANA tz e.g. "America/New_York"
    dst_observed INTEGER NOT NULL DEFAULT 1, -- 0 or 1
    phone TEXT NOT NULL,
    preferred_contact_method TEXT,  -- phone, sms, email
    best_call_day TEXT,             -- e.g., "Monday" or "Weekend"
    best_call_start TEXT NOT NULL,  -- "HH:MM"
    best_call_end TEXT NOT NULL,    -- "HH:MM"
    call_window_code TEXT,          -- code for call window
    call_window_desc TEXT,          -- description of call window
    last_contact_date TEXT,         -- YYYY-MM-DD
    missed_payment INTEGER NOT NULL DEFAULT 0, -- 0 or 1
    how_long INTEGER NOT NULL,      -- estimated call duration
    amount_due REAL DEFAULT 0.0,
    days_past_due INTEGER DEFAULT 0,
    risk_score INTEGER DEFAULT 0,
    call_attempts_count INTEGER DEFAULT 0,
    successful_contact_rate REAL DEFAULT 0.0,
    call_sid TEXT,
    call_status TEXT,
    call_duration INTEGER,
    call_start_time TEXT,
    call_end_time TEXT,
    call_price REAL
);
"""

# -------------------------------------------------------------------
# Sample Inserts
# -------------------------------------------------------------------
SAMPLE_INSERTS = [
    ("Amy Gonzales", "IA", "America/Los_Angeles", 0, "(771)967-7351", "phone", "Saturday",
     "15:30", "22:15", "CW1", "Evening Window", "2025-08-05", 1, 88, 4775.10, 347, 16, 15, 0.37,
     None, None, None, None, None, None),

    ("Kerry Reyes", "MI", "Asia/Kolkata", 0, "+1-052-074-2414x7865", "phone", "Tuesday",
     "15:45", "08:45", "CW2", "Odd Hours Window", "2025-02-15", 1, 85, 2024.37, 115, 3, 0, 0.71,
     None, None, None, None, None, None),

    ("Craig Henderson", "MN", "America/New_York", 0, "181-924-5450", "sms", "Monday",
     "18:00", "22:30", "CW3", "Late Evening Window", "2025-01-04", 0, 76, 259.30, 332, 90, 3, 0.48,
     None, None, None, None, None, None),
]

# -------------------------------------------------------------------
# Setup DB + Sample Data
# -------------------------------------------------------------------
def setup():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute(CREATE_SQL)
    conn.commit()

    # Insert sample rows if table empty
    cur.execute("SELECT COUNT(*) FROM customers")
    if cur.fetchone()[0] == 0:
        # cur.executemany("""
        #     INSERT INTO customers (
        #         name, state, timezone, dst_observed, phone, preferred_contact_method,
        #         best_call_day, best_call_start, best_call_end, call_window_code, call_window_desc,
        #         last_contact_date, missed_payment, how_long, amount_due, days_past_due, risk_score,
        #         call_attempts_count, successful_contact_rate,
        #         call_sid, call_status, call_duration, call_start_time, call_end_time, call_price
        #     )
        #     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        # """, SAMPLE_INSERTS)
        # conn.commit()
        #logger.info("✅ Inserted sample rows.")
        logger.info(" customers has 0 rows.")
    else:
        logger.info("ℹ️ Table already has rows; skipping sample inserts.")

    conn.close()

# -------------------------------------------------------------------
# Import CSV Data
# -------------------------------------------------------------------
def import_csv():
    conn = sqlite3.connect(DB)
    try:
        df = pd.read_csv(CSV_FILE, nrows=200)
        df = df.where(pd.notnull(df), None)  # Replace NaNs with None
        df.to_sql("customers", conn, if_exists="append", index=False)
        conn.commit()
        logger.info(f"✅ Imported {len(df)} rows from {CSV_FILE}")
    except FileNotFoundError:
        logger.warning(f"⚠️ CSV file '{CSV_FILE}' not found. Skipping import.")
    finally:
        conn.close()

# -------------------------------------------------------------------
# Entrypoint
# -------------------------------------------------------------------
if __name__ == "__main__":
    setup()
    import_csv()
