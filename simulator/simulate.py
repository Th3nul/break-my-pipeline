
import argparse
import random
from datetime import datetime, timedelta

from db import get_connection


def parse_args():
    parser = argparse.ArgumentParser(description="Generate shop orders for one simulated day.")
    parser.add_argument("--date", default=datetime.now().strftime("%Y-%m-%d"),
                        help="Day to simulate, YYYY-MM-DD")
    parser.add_argument("--orders", type=int, default=5, help="Number of orders to create")
    parser.add_argument("--seed", type=int, default=None,
                        help="Random seed for reproducible runs")
    return parser.parse_args()


def main():
    args = parse_args()
    rng = random.Random(args.seed)
    day = datetime.strptime(args.date, "%Y-%m-%d")

    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT customer_id FROM customers")
                customer_ids = [row[0] for row in cur.fetchall()]
                cur.execute("SELECT product_id, price FROM products")
                products = cur.fetchall()

                for _ in range(args.orders):
                    created_at = day + timedelta(seconds=rng.randint(0, 86399))
                    customer_id = rng.choice(customer_ids)
                    cur.execute(
                        "INSERT INTO orders (customer_id, status, created_at, updated_at) "
                        "VALUES (%s, 'completed', %s, %s) RETURNING order_id",
                        (customer_id, created_at, created_at),
                    )
                    order_id = cur.fetchone()[0]
                    for product_id, price in rng.sample(products, rng.randint(1, 3)):
                        cur.execute(
                            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
                            "VALUES (%s, %s, %s, %s)",
                            (order_id, product_id, rng.randint(1, 2), price),
                        )
        print(f"Created {args.orders} orders for {args.date}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
