"""
Seed data initialization script.

Generates sample CSV and JSON data files for the e-commerce agent system.
Run this script to populate the backend/data directory with test data.
"""
import csv
import json
import os
from datetime import datetime, timedelta

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "backend", "data")


def ensure_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def seed_orders():
    """Generate sample orders data."""
    orders = [
        {"order_id": "ORD20240601001", "customer_id": "CUS001", "customer_name": "张三", "status": "delivered",
         "total_amount": "2999.00", "created_at": "2024-06-01 10:30:00", "shipping_address": "北京市朝阳区建国路88号",
         "tracking_number": "SF1234567890", "product_sku": "SKU-IPHONE-001", "product_name": "iPhone 15 Pro Max 256GB"},
        {"order_id": "ORD20240601002", "customer_id": "CUS002", "customer_name": "李四", "status": "shipped",
         "total_amount": "1599.00", "created_at": "2024-06-02 14:20:00", "shipping_address": "上海市浦东新区张江路100号",
         "tracking_number": "SF1234567891", "product_sku": "SKU-AIRPODS-001", "product_name": "AirPods Pro 2"},
        {"order_id": "ORD20240601003", "customer_id": "CUS003", "customer_name": "王五", "status": "delivered",
         "total_amount": "899.00", "created_at": "2024-06-03 09:15:00", "shipping_address": "广州市天河区天河路200号",
         "tracking_number": "YT1234567892", "product_sku": "SKU-KEYB-001", "product_name": "机械键盘 K3"},
        {"order_id": "ORD20240601004", "customer_id": "CUS004", "customer_name": "赵六", "status": "returning",
         "total_amount": "4599.00", "created_at": "2024-06-05 16:45:00", "shipping_address": "深圳市南山区科技园路50号",
         "tracking_number": "SF1234567893", "product_sku": "SKU-MACBOOK-001", "product_name": "MacBook Air M3"},
        {"order_id": "ORD20240601005", "customer_id": "CUS005", "customer_name": "孙七", "status": "cancelled",
         "total_amount": "1299.00", "created_at": "2024-06-06 11:00:00", "shipping_address": "杭州市西湖区文三路300号",
         "tracking_number": "", "product_sku": "SKU-HEADPHONE-001", "product_name": "索尼降噪耳机 WH-1000XM5"},
    ]

    filepath = os.path.join(DATA_DIR, "orders.csv")
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=orders[0].keys())
        writer.writeheader()
        writer.writerows(orders)
    print(f"✅ Created {filepath} ({len(orders)} orders)")


def seed_returns():
    """Generate sample returns data."""
    returns = [
        {"return_id": "R001", "order_id": "ORD20240601004", "customer_id": "CUS004", "product_sku": "SKU-MACBOOK-001",
         "return_reason_text": "收到电脑屏幕有坏点，开机就发现了", "return_category": "质量问题-屏幕",
         "return_date": "2024-06-10", "refund_amount": "4599.00", "is_approved": "true"},
        {"return_id": "R002", "order_id": "ORD20240601006", "customer_id": "CUS001", "product_sku": "SKU-CASE-001",
         "return_reason_text": "手机壳尺寸不匹配", "return_category": "尺寸不符",
         "return_date": "2024-06-15", "refund_amount": "699.00", "is_approved": "true"},
        {"return_id": "R003", "order_id": "ORD20240601009", "customer_id": "CUS002", "product_sku": "SKU-MOUSE-001",
         "return_reason_text": "鼠标滚轮有异响", "return_category": "质量问题-滚轮",
         "return_date": "2024-06-20", "refund_amount": "399.00", "is_approved": "true"},
    ]

    filepath = os.path.join(DATA_DIR, "returns.csv")
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=returns[0].keys())
        writer.writeheader()
        writer.writerows(returns)
    print(f"✅ Created {filepath} ({len(returns)} returns)")


def seed_conversations():
    """Generate sample conversation data."""
    conversations = [
        {"session_id": "SESS001", "user_message": "我买的手机屏幕有坏点",
         "agent_reply": "您好，请提供订单号，我来为您查询换货流程。",
         "sentiment": "negative", "timestamp": "2024-06-11 10:30:00",
         "customer_id": "CUS004", "order_id": "ORD20240601004"},
        {"session_id": "SESS001", "user_message": "订单号是ORD20240601004",
         "agent_reply": "已查询到您的订单，为您发起换货申请。",
         "sentiment": "neutral", "timestamp": "2024-06-11 10:32:00",
         "customer_id": "CUS004", "order_id": "ORD20240601004"},
        {"session_id": "SESS002", "user_message": "鼠标滚轮有异响",
         "agent_reply": "为您登记售后检测。",
         "sentiment": "negative", "timestamp": "2024-06-22 09:00:00",
         "customer_id": "CUS002", "order_id": "ORD20240601009"},
    ]

    filepath = os.path.join(DATA_DIR, "conversations.csv")
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=conversations[0].keys())
        writer.writeheader()
        writer.writerows(conversations)
    print(f"✅ Created {filepath} ({len(conversations)} conversations)")


def seed_knowledge():
    """Generate sample knowledge base data."""
    knowledge = [
        {"id": "FAQ001", "category": "退货政策", "question": "退货时效是多久？",
         "answer": "自签收之日起7天内支持无理由退货，15天内支持质量问题退换货。",
         "keywords": ["退货", "时效", "7天", "15天"]},
        {"id": "FAQ002", "category": "退款流程", "question": "退款多久到账？",
         "answer": "退款在商家确认收货后3-5个工作日原路返回。",
         "keywords": ["退款", "到账", "时间"]},
        {"id": "FAQ003", "category": "物流问题", "question": "物流信息不更新怎么办？",
         "answer": "超过48小时未更新请联系客服，我们会与物流公司核实。",
         "keywords": ["物流", "不更新", "快递"]},
    ]

    filepath = os.path.join(DATA_DIR, "knowledge.json")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(knowledge, f, ensure_ascii=False, indent=2)
    print(f"✅ Created {filepath} ({len(knowledge)} entries)")


if __name__ == "__main__":
    print("🌱 Seeding e-commerce agent system data...")
    ensure_dir()
    seed_orders()
    seed_returns()
    seed_conversations()
    seed_knowledge()
    print("🎉 Data seeding complete!")
