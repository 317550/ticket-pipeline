"""
Handles persistent storage of processed tickets using SQLite.

This module provides functions to initialize the database and save ticket
processing results. It uses Python's built-in sqlite3 module, so no
additional dependencies are required.
"""

import sqlite3
import json
from datetime import datetime
from typing import Dict, Any, Optional
import os


DB_PATH = os.path.join(os.path.dirname(__file__), "..", "tickets.db")


def get_db_connection() -> sqlite3.Connection:
    """
    Returns a connection to the SQLite database.

    Creates the database file if it doesn't exist.
    """
    # Ensure the directory exists
    db_dir = os.path.dirname(DB_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """
    Initializes the database by creating the tickets table if it doesn't exist.
    Should be called once when the application starts.
    """
    conn = get_db_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT,
                issue_type TEXT,
                sentiment TEXT,
                summary TEXT,
                user_input TEXT,
                search_results TEXT,
                raw_state TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
    finally:
        conn.close()


def save_ticket(state: Dict[str, Any]) -> int:
    """
    Saves a processed ticket state to the database.

    Args:
        state: The full State dictionary returned by the pipeline.

    Returns:
        The row ID of the inserted record.

    Raises:
        sqlite3.Error: If the database operation fails.
    """
    # Extract fields from state with default values
    order_id = state.get("order_id")
    issue_type = state.get("issue_type")
    sentiment = state.get("sentiment")
    summary = state.get("summary")
    user_input = state.get("user_input", "")

    # Convert search_results list to JSON string for storage
    search_results = state.get("search_results", [])
    search_results_json = json.dumps(search_results, ensure_ascii=False)

    # Store the entire state as JSON for debugging/audit purposes
    raw_state_json = json.dumps(state, ensure_ascii=False, default=str)

    conn = get_db_connection()
    try:
        cursor = conn.execute("""
            INSERT INTO tickets (
                order_id, issue_type, sentiment, summary,
                user_input, search_results, raw_state
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            order_id,
            issue_type,
            sentiment,
            summary,
            user_input,
            search_results_json,
            raw_state_json
        ))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def query_tickets(limit: int = 10, sentiment: Optional[str] = None) -> list:
    """
    Retrieves recent tickets from the database.

    Args:
        limit: Maximum number of records to return.
        sentiment: Optional filter by sentiment value.

    Returns:
        A list of dictionaries representing the tickets.
    """
    conn = get_db_connection()
    try:
        if sentiment:
            cursor = conn.execute("""
                SELECT id, order_id, issue_type, sentiment, summary,
                       user_input, created_at
                FROM tickets
                WHERE sentiment = ?
                ORDER BY created_at DESC
                LIMIT ?
            """, (sentiment, limit))
        else:
            cursor = conn.execute("""
                SELECT id, order_id, issue_type, sentiment, summary,
                       user_input, created_at
                FROM tickets
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,))

        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_ticket_by_order(order_id: str) -> Optional[dict]:
    """
    Retrieves a ticket by its order ID.

    Args:
        order_id: The order ID to search for.

    Returns:
        A dictionary representing the ticket, or None if not found.
    """
    conn = get_db_connection()
    try:
        cursor = conn.execute("""
            SELECT id, order_id, issue_type, sentiment, summary,
                   user_input, created_at
            FROM tickets
            WHERE order_id = ?
            ORDER BY created_at DESC
            LIMIT 1
        """, (order_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_stats() -> Dict[str, Any]:
    """
    Returns basic statistics about the tickets stored.

    Returns:
        A dictionary with total count and sentiment distribution.
    """
    conn = get_db_connection()
    try:
        total = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]

        sentiment_counts = conn.execute("""
            SELECT sentiment, COUNT(*) as count
            FROM tickets
            GROUP BY sentiment
        """).fetchall()

        sentiment_dist = {row["sentiment"]: row["count"] for row in sentiment_counts}

        return {
            "total": total,
            "sentiment_distribution": sentiment_dist
        }
    finally:
        conn.close()