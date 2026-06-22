"""Database utilities and mock data loading."""
import csv
import json
import os
from typing import Optional

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


def _load_csv(filename: str) -> list[dict]:
    """Load data from a CSV file."""
    filepath = os.path.join(DATA_DIR, filename)
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _load_json(filename: str) -> list[dict]:
    """Load data from a JSON file."""
    filepath = os.path.join(DATA_DIR, filename)
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def get_orders() -> list[dict]:
    """Get all orders."""
    return _load_csv("orders.csv")


def get_order_by_id(order_id: str) -> Optional[dict]:
    """Get order by order_id."""
    orders = get_orders()
    for o in orders:
        if o["order_id"] == order_id:
            return o
    return None


def get_orders_by_customer(customer_id: str) -> list[dict]:
    """Get orders by customer ID."""
    orders = get_orders()
    return [o for o in orders if o["customer_id"] == customer_id]


def get_returns() -> list[dict]:
    """Get all return records."""
    return _load_csv("returns.csv")


def get_returns_by_date_range(start_date: str, end_date: str) -> list[dict]:
    """Get returns within a date range."""
    returns = get_returns()
    result = []
    for r in returns:
        if start_date <= r["return_date"][:10] <= end_date:
            result.append(r)
    return result


def get_conversations() -> list[dict]:
    """Get all conversation records."""
    return _load_csv("conversations.csv")


def get_conversation_by_session(session_id: str) -> list[dict]:
    """Get all messages for a session."""
    convs = get_conversations()
    return [c for c in convs if c["session_id"] == session_id]


def get_knowledge_base() -> list[dict]:
    """Get knowledge base entries."""
    return _load_json("knowledge.json")


def search_knowledge(keyword: str, top_k: int = 5) -> list[dict]:
    """Simple keyword-based knowledge search (fallback when vector search isn't available)."""
    kb = get_knowledge_base()
    keyword_lower = keyword.lower()

    scored = []
    for entry in kb:
        score = 0.0
        # Check question match
        if keyword_lower in entry["question"].lower():
            score += 0.5
        # Check answer match
        if keyword_lower in entry["answer"].lower():
            score += 0.3
        # Check keywords match
        for kw in entry.get("keywords", []):
            if keyword_lower in kw.lower():
                score += 0.2
                break
        if score > 0:
            scored.append((entry, score))

    scored.sort(key=lambda x: x[1], reverse=True)
    return [s[0] for s in scored[:top_k]]


def get_user_profile(customer_id: str) -> dict:
    """Get user profile summary."""
    orders = get_orders_by_customer(customer_id)
    returns = get_returns()
    user_returns = [r for r in returns if r["customer_id"] == customer_id]

    return {
        "customer_id": customer_id,
        "total_orders": len(orders),
        "total_returns": len(user_returns),
        "total_return_amount": sum(float(r["refund_amount"]) for r in user_returns),
        "return_rate": len(user_returns) / len(orders) if orders else 0,
    }
