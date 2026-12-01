
import argparse
import random
from collections import Counter
from datetime import datetime

from psycopg2.extras import execute_values

from db import get_connection
from patterns import orders_for_day, random_time


def parse_args():
    parser = argparse.ArgumentParser(description="Generate shop orders for one simulated day.")
    parser.add_argument("--date", default=datetime.now().strftime("%Y-%m-%d"),
                        help="Day to simulate, YYYY-MM-DD")
    parser.add_argument("--orders", type=int, default=None,
                        help="Override the number of orders (default: realistic volume for that day)")
    parser.add_argument("--seed", type=int, default=None,
                        help="Random seed for reproducible runs")
    parser.add_argument("--dry-run", action="store_true",
                        help="Show what would be created without writing to the database")
    return parser.parse_args()


def build_orders(day, rng, count, customer_ids, products):
    """Build the day's orders in memory. Nothing touches the database here."""
    orders = []
    for _ in range(count):
        items = []
        for product_id, price in rng.sample(products, rng.randint(1, 3)):
            quantity = rng.choices([1, 2, 3], weights=[85, 12, 3])[0]
            items.append((product_id, quantity, price))
        orders.append({
            "customer_id": rng.choice(customer_ids),
            "created_at": random_time(day, rng),
            "items": items,
        })
    orders.sort(key=lambda order: order["created_at"])
    return orders


def write_orders(cur, orders):
    """Save all orders and their items with bulk inserts."""
    if not orders:
        return

    cur.execute("SELECT nextval('orders_order_id_seq') FROM generate_series(1, %s)",
                (len(orders),))
    order_ids = sorted(row[0] for row in cur.fetchall())

    order_rows = []
    item_rows = []
    for order_id, order in zip(order_ids, orders):
        order_rows.append((order_id, order["customer_id"], "completed",
                           order["created_at"], order["created_at"]))
        for product_id, quantity, price in order["items"]:
            item_rows.append((order_id, product_id, quantity, price))

    execute_values(cur,
                   "INSERT INTO orders (order_id, customer_id, status, created_at, updated_at) VALUES %s",
                   order_rows)
    execute_values(cur,
                   "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES %s",
                   item_rows)


def show_summary(day, orders, wrote):
    verb = "Created" if wrote else "[dry run] Would create"
    print(f"{verb} {len(orders)} orders for {day:%Y-%m-%d} ({day:%A})")
    if not orders:
        return

    by_hour = Counter(order["created_at"].hour for order in orders)
    busiest = max(by_hour.values())
    for hour in range(24):
        n = by_hour.get(hour, 0)
        print(f"{hour:02d}:00 {'#' * (n * 40 // busiest)} {n}")


def main():
    args = parse_args()
    rng = random.Random(args.seed)
    day = datetime.strptime(args.date, "%Y-%m-%d")
    count = args.orders if args.orders is not None else orders_for_day(day, rng)

    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT customer_id FROM customers")
                customer_ids = [row[0] for row in cur.fetchall()]
                cur.execute("SELECT product_id, price FROM products")
                products = cur.fetchall()

                orders = build_orders(day, rng, count, customer_ids, products)
                if not args.dry_run:
                    write_orders(cur, orders)
                show_summary(day, orders, wrote=not args.dry_run)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
