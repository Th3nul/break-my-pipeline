
import argparse
import random
from collections import Counter
from datetime import datetime, timedelta

from psycopg2.extras import execute_values

if __package__:
    from .db import get_connection
    from .patterns import (REFUND_DAILY_RATE, REFUND_WINDOW_DAYS, basket_size,
                           new_order_status, orders_for_day, pick_products,
                           popularity, quantity, random_time, status_updated_at)
else:
    from db import get_connection
    from patterns import (REFUND_DAILY_RATE, REFUND_WINDOW_DAYS, basket_size,
                          new_order_status, orders_for_day, pick_products,
                          popularity, quantity, random_time, status_updated_at)


def parse_args():
    parser = argparse.ArgumentParser(description="Generate shop orders for simulated days.")

    parser.add_argument("--date", default=datetime.now().strftime("%Y-%m-%d"),
                        help="Starting date to simulate, YYYY-MM-DD")

    parser.add_argument("--days", type=int, default=1,
                        help="Number of consecutive days to simulate")

    parser.add_argument("--orders", type=int, default=None,
                        help="Override the number of orders (default: realistic volume)")

    parser.add_argument("--seed", type=int, default=None,
                        help="Random seed for reproducible runs")

    parser.add_argument("--dry-run", action="store_true",
                        help="Show what would be created without writing to the database")

    parser.add_argument("--force", action="store_true",
                        help="Simulate a day even if it was already simulated (testing only)")

    parser.add_argument("--histogram", action="store_true",
                        help="Print orders per hour")

    return parser.parse_args()



def build_orders(day, rng, count, customers, customer_weights, products, product_weights):
    """Build the day's orders in memory. Nothing touches the database here."""
    orders = []
    for _ in range(count):
        items = [(product_id, quantity(rng), price)
                 for product_id, price in pick_products(rng, products, product_weights,
                                                        basket_size(rng))]
        created_at = random_time(day, rng)
        status = new_order_status(rng)
        orders.append({
            "customer_id": rng.choices(customers, weights=customer_weights)[0],
            "created_at": created_at,
            "status": status,
            "updated_at": status_updated_at(status, created_at, rng),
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
        order_rows.append((order_id, order["customer_id"], order["status"],
                           order["created_at"], order["updated_at"]))
        for product_id, quantity_, price in order["items"]:
            item_rows.append((order_id, product_id, quantity_, price))

    execute_values(cur,
                   "INSERT INTO orders (order_id, customer_id, status, created_at, updated_at) VALUES %s",
                   order_rows)
    execute_values(cur,
                   "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES %s",
                   item_rows)


def choose_refunds(cur, day, rng):
    """Pick older completed orders that get refunded today."""
    cur.execute(
        "SELECT order_id FROM orders "
        "WHERE status = 'completed' AND created_at >= %s AND created_at < %s "
        "ORDER BY order_id",
        (day - timedelta(days=REFUND_WINDOW_DAYS), day),
    )
    refunds = []
    for (order_id,) in cur.fetchall():
        if rng.random() < REFUND_DAILY_RATE:
            refunds.append((order_id, random_time(day, rng)))
    return refunds


def apply_refunds(cur, refunds):
    """Change old orders to 'refunded' and move their updated_at forward."""
    if not refunds:
        return
    execute_values(
        cur,
        "UPDATE orders AS o SET status = 'refunded', updated_at = v.ts "
        "FROM (VALUES %s) AS v(order_id, ts) WHERE o.order_id = v.order_id",
        refunds,
        template="(%s, %s::timestamp)",
    )


def already_simulated(cur, day):
    cur.execute("SELECT 1 FROM ops.simulator_runs WHERE sim_date = %s", (day.date(),))
    return cur.fetchone() is not None


def log_run(cur, day, orders_created, refunds_applied, seed):
    cur.execute(
        "INSERT INTO ops.simulator_runs (sim_date, orders_created, refunds_applied, seed) "
        "VALUES (%s, %s, %s, %s) "
        "ON CONFLICT (sim_date) DO UPDATE SET "
        "orders_created = ops.simulator_runs.orders_created + EXCLUDED.orders_created, "
        "refunds_applied = ops.simulator_runs.refunds_applied + EXCLUDED.refunds_applied, "
        "seed = EXCLUDED.seed, run_at = now()",
        (day.date(), orders_created, refunds_applied, seed),
    )


def show_summary(day, orders, refunds, wrote, histogram):
    verb = "Created" if wrote else "[dry run] Would create"
    counts = Counter(order["status"] for order in orders)
    parts = ", ".join(f"{n} {status}" for status, n in sorted(counts.items()))
    print(f"{verb} {len(orders)} orders for {day:%Y-%m-%d} ({day:%A}): {parts}; "
          f"refunds of older orders: {len(refunds)}")
    if histogram and orders:
        by_hour = Counter(order["created_at"].hour for order in orders)
        busiest = max(by_hour.values())
        for hour in range(24):
            n = by_hour.get(hour, 0)
            print(f"{hour:02d}:00 {'#' * (n * 40 // busiest)} {n}")


def simulate_day(conn, day, args):
    """Simulate one day in one transaction. Returns False if the day was skipped."""
    if args.seed is not None:
        rng = random.Random(f"{args.seed}-{day:%Y-%m-%d}")
    else:
        rng = random.Random()

    with conn:
        with conn.cursor() as cur:
            if already_simulated(cur, day):
                if not args.force and not args.dry_run:
                    print(f"{day:%Y-%m-%d} was already simulated. Skipping (use --force to add more).")
                    return False
                print(f"Note: {day:%Y-%m-%d} was already simulated.")

            cur.execute("SELECT customer_id, created_at FROM customers ORDER BY customer_id")
            customers = [cid for cid, signed_up in cur.fetchall() if signed_up < day]
            if not customers:
                raise SystemExit(f"No customers had signed up before {day:%Y-%m-%d}. "
                                 "Pick a later date or fix the signup dates.")
            cur.execute("SELECT product_id, price FROM products ORDER BY product_id")
            products = cur.fetchall()

            count = args.orders if args.orders is not None else orders_for_day(day, rng)
            customer_weights = [popularity("customer", cid, 3) for cid in customers]
            product_weights = [popularity("product", pid, 4) for pid, _ in products]

            orders = build_orders(day, rng, count, customers, customer_weights,
                                  products, product_weights)
            refunds = choose_refunds(cur, day, rng)

            if not args.dry_run:
                write_orders(cur, orders)
                apply_refunds(cur, refunds)
                log_run(cur, day, len(orders), len(refunds), args.seed)
            show_summary(day, orders, refunds, wrote=not args.dry_run, histogram=args.histogram)
            return True



def main():
    args = parse_args()

    if args.days < 1:
        raise SystemExit("--days must be at least 1.")

    start_day = datetime.strptime(args.date, "%Y-%m-%d")

    conn = get_connection()

    try:
        for offset in range(args.days):
            day = start_day + timedelta(days=offset)
            simulate_day(conn, day, args)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
