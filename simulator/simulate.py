
import argparse
import random
from collections import Counter
from datetime import datetime, timedelta

from psycopg2.extras import execute_values

from db import get_connection
from patterns import (
    basket_size,
    orders_for_day,
    pick_products,
    popularity,
    quantity,
    random_time,
)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate shop orders for one simulated day."
    )

    parser.add_argument(
        "--date",
        default=datetime.now().strftime("%Y-%m-%d"),
        help="Day to simulate, YYYY-MM-DD"
    )
    parser.add_argument(
        "--orders",
        type=int,
        default=None,
        help="Override the number of orders"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducible runs"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be created without writing to the database"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Allow generation even if orders already exist for the date"
    )

    args = parser.parse_args()

    if args.orders is not None and args.orders < 0:
        parser.error("--orders cannot be negative")

    return args


def build_orders(day, rng, count, customers, customer_weights, products, product_weights):
    """Build the day's orders in memory."""
    orders = []

    for _ in range(count):
        items = []

        for product_id, price in pick_products(
            rng, products, product_weights, basket_size(rng)
        ):
            items.append((product_id, quantity(rng), price))

        orders.append({
            "customer_id": rng.choices(customers, weights=customer_weights)[0],
            "created_at": random_time(day, rng),
            "items": items,
        })

    orders.sort(key=lambda order: order["created_at"])
    return orders


def check_existing_orders(cur, day):
    """Return the number of existing orders for the requested date."""
    next_day = day + timedelta(days=1)

    cur.execute(
        """
        SELECT COUNT(*)
        FROM orders
        WHERE created_at >= %s
          AND created_at < %s
        """,
        (day, next_day)
    )

    return cur.fetchone()[0]


def write_orders(cur, orders):
    """Save all orders and their items with bulk inserts."""
    if not orders:
        return

    cur.execute(
        "SELECT nextval('orders_order_id_seq') FROM generate_series(1, %s)",
        (len(orders),)
    )
    order_ids = sorted(row[0] for row in cur.fetchall())

    order_rows = []
    item_rows = []

    for order_id, order in zip(order_ids, orders):
        order_rows.append((
            order_id,
            order["customer_id"],
            "completed",
            order["created_at"],
            order["created_at"]
        ))

        for product_id, quantity_, price in order["items"]:
            item_rows.append((order_id, product_id, quantity_, price))

    execute_values(
        cur,
        """
        INSERT INTO orders
        (order_id, customer_id, status, created_at, updated_at)
        VALUES %s
        """,
        order_rows
    )

    execute_values(
        cur,
        """
        INSERT INTO order_items
        (order_id, product_id, quantity, unit_price)
        VALUES %s
        """,
        item_rows
    )


def show_summary(day, orders, wrote):
    verb = "Created" if wrote else "[dry run] Would create"

    print(
        f"{verb} {len(orders)} orders for "
        f"{day:%Y-%m-%d} ({day:%A})"
    )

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
    count = (
        args.orders
        if args.orders is not None
        else orders_for_day(day, rng)
    )

    conn = get_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                existing_orders = check_existing_orders(cur, day)

                if existing_orders and not args.force:
                    raise SystemExit(
                        f"Orders already exist for {args.date}: "
                        f"{existing_orders} orders. "
                        "Use --force to allow generation."
                    )

                cur.execute(
                    "SELECT customer_id, created_at FROM customers"
                )

                customers = [
                    cid for cid, signed_up in cur.fetchall()
                    if signed_up < day
                ]

                if not customers and count > 0:
                    raise SystemExit(
                        f"No customers had signed up before {args.date}. "
                        "Run sql/06_spread_signup_dates.sql first, "
                        "or pick a later date."
                    )

                cur.execute(
                    "SELECT product_id, price FROM products"
                )
                products = cur.fetchall()

                if count > 0 and not products:
                    raise SystemExit("No products available.")

                customer_weights = [
                    popularity("customer", cid, 3)
                    for cid in customers
                ]

                product_weights = [
                    popularity("product", pid, 4)
                    for pid, _ in products
                ]

                orders = build_orders(
                    day,
                    rng,
                    count,
                    customers,
                    customer_weights,
                    products,
                    product_weights
                )

                if not args.dry_run:
                    write_orders(cur, orders)

                show_summary(
                    day,
                    orders,
                    wrote=not args.dry_run
                )

    finally:
        conn.close()


if __name__ == "__main__":
    main()
