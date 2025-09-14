import pytz
from datetime import datetime, time
import logging
import sqlite3
import os
import aiosqlite
import asyncio
from zoneinfo import ZoneInfo
import pandas as pd
import json
import re
from typing import List
from dotenv import load_dotenv

# from google.adk.agents import Agent
# from google.adk.models.lite_llm import LiteLlm
from twilio_tools import call_customer

load_dotenv()
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "customers.db")


def get_all_customers_df():
    """Load all customers from SQLite into a DataFrame."""
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM customers", conn)
    conn.close()
    return df

def get_all_customers() -> str:
    """Return all customers from the database in JSON format."""
    df = get_all_customers_df()
    return df.to_json(orient="records")



def get_customer_info(name: str) -> str:
    """Fetch detailed customer information from the database by name."""
    logger.info(f"Fetching info for customer: {name}")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT customer_id, name, phone, missed_payment, best_call_start, best_call_end, best_call_day,
               timezone, dst_observed, how_long, state, last_contact_date, preferred_contact_method,
               amount_due, days_past_due, risk_score, call_window_code, call_window_desc,
               call_sid, call_status, call_duration, call_start_time, call_end_time, call_price
        FROM customers
        WHERE name LIKE ?
    """, (f"%{name}%",))
    result = c.fetchone()
    conn.close()

    if result:
        return (
            f"Customer ID: {result[0]}\n"
            f"Customer: {result[1]} | Phone: {result[2]}\n"
            f"Missed Payment: {result[3]}\n"
            f"Best Call Window: {result[4]} - {result[5]} ({result[6]})\n"
            f"Timezone: {result[7]} | DST Observed: {result[8]}\n"
            f"Duration: {result[9]} mins | State: {result[10]}\n"
            f"Last Contact: {result[11] or 'N/A'}\n"
            f"Preferred Contact: {result[12]}\n"
            f"Amount Due: ${result[13]:.2f} | Days Past Due: {result[14]}\n"
            f"Risk Score: {result[15]}\n"
            f"Call Window: {result[16]} - {result[17]}\n"
            f"Last Call SID: {result[18]} | Status: {result[19]} | Duration: {result[20]}\n"
            f"Call Start: {result[21]} | End: {result[22]} | Price: {result[23]}"
        )
    else:
        return f"No customer found with name '{name}'."


def list_defaulted_customers() -> str:
    """Lists all customers who have missed payments with more detail."""
    logger.info("Listing all defaulted customers...")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT customer_id, name, phone, timezone, best_call_start, best_call_end,
               best_call_day, amount_due, days_past_due, risk_score, how_long, state,
               missed_payment, call_window_code, call_window_desc
        FROM customers
        WHERE missed_payment = 1
        ORDER BY amount_due DESC
    """)
    results = c.fetchall()
    conn.close()

    if not results:
        return "No customers with outstanding dues."

    return "\n".join([
        (
            f"ID: {customer_id} | {name} | Phone: {phone} | Timezone: {timezone} | "
            f"Best Call Window: {best_call_start} - {best_call_end} ({best_call_day}) | "
            f"Amount Due: ${amount_due:.2f} | Days Past Due: {days_past_due} | "
            f"Risk Score: {risk_score} | Duration: {how_long} mins | State: {state} | "
            f"Missed Payment: {'Yes' if missed_payment else 'No'} | "
            f"Call Window: {call_window_code} ({call_window_desc})"
        )
        for customer_id, name, phone, timezone, best_call_start, best_call_end,
        best_call_day, amount_due, days_past_due, risk_score, how_long, state,
        missed_payment, call_window_code, call_window_desc in results
    ])


def call_customer_by_name(name: str, message: str = "This is a reminder about your pending loan dues.") -> str:
    """Calls a customer by name with a message."""
    logger.info(f"Calling customer: {name}")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT phone FROM customers WHERE name LIKE ?", (f"%{name}%",))
    result = c.fetchone()
    conn.close()

    if not result:
        return f"No customer found with name '{name}'."

    phone = result[0]
    logging.info(f"Calling {name} at {phone}...")
    return call_customer(name=name, to_number=phone, message=message)


async def get_customers_to_call() -> list:
    """
    Returns a list of customers who:
      - missed_payment = 1
      - current local time in their timezone is within best_call_start..best_call_end
    """
    print("Fetching customers to call...")
    out = []
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        q = """
        SELECT customer_id, name, phone, missed_payment, best_call_start, best_call_end,
               timezone, best_call_day, amount_due, days_past_due, risk_score, call_window_code, call_window_desc
        FROM customers
        WHERE missed_payment = 1
        """
        async with db.execute(q) as cur:
            rows = await cur.fetchall()
            for r in rows:
                tz_str = r["timezone"]
                try:
                    tz = ZoneInfo(tz_str)
                except Exception:
                    continue
                now_local = datetime.now(tz).time()
                start = time_from_hhmm(r["best_call_start"])
                end = time_from_hhmm(r["best_call_end"])
                if within_window(now_local, start, end):
                    out.append({
                        "customer_id": r["customer_id"],
                        "name": r["name"],
                        "phone": r["phone"],
                        "timezone": tz_str,
                        "best_call_start": r["best_call_start"],
                        "best_call_end": r["best_call_end"],
                        "best_call_day": r["best_call_day"],
                        "amount_due": r["amount_due"],
                        "days_past_due": r["days_past_due"],
                        "risk_score": r["risk_score"],
                        "call_window_code": r["call_window_code"],
                        "call_window_desc": r["call_window_desc"]
                    })
    return out


# Utility functions
def time_from_hhmm(hhmm: str) -> time:
    """Convert 'HH:MM' string into time object."""
    if not hhmm:
        return time(0, 0)
    h, m = map(int, hhmm.split(":"))
    return time(h, m)


def within_window(now: time, start: time, end: time) -> bool:
    """Check if current time is within call window (handles overnight windows too)."""
    if start <= end:
        return start <= now <= end
    else:
        return now >= start or now <= end
