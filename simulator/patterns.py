
import random
from datetime import timedelta


BASE_ORDERS_PER_DAY = 120
WEEKEND_MULTIPLIER = 1.3
NOISE = 0.2

HOUR_WEIGHTS = [
    1, 1, 1, 1, 1, 2, 3, 4, 5, 6, 6, 7,
    8, 7, 6, 6, 6, 7, 8, 10, 11, 11, 8, 4
]

REFUND_DAILY_RATE = 0.0073
REFUND_WINDOW_DAYS = 7


def orders_for_day(day, rng, base=BASE_ORDERS_PER_DAY):
    """How many orders to create on this day."""
    count = base * rng.uniform(1 - NOISE, 1 + NOISE)

    if day.weekday() >= 5:
        count *= WEEKEND_MULTIPLIER

    return round(count)


def random_time(day, rng):
    """A random moment on this day, following the hourly curve."""
    hour = rng.choices(range(24), weights=HOUR_WEIGHTS)[0]

    return day.replace(
        hour=hour,
        minute=rng.randint(0, 59),
        second=rng.randint(0, 59),
        microsecond=0
    )


def popularity(kind, item_id, power):
    """A fixed popularity score for a product or customer.

    The same ID always gets the same score, so best-sellers and loyal
    customers stay the same on every run. A higher power makes the
    difference between popular and unpopular bigger.
    """
    return random.Random(f"{kind}-{item_id}").random() ** power


def basket_size(rng):
    """How many different products are in an order."""
    return rng.choices([1, 2, 3, 4], weights=[50, 30, 15, 5])[0]


def quantity(rng):
    """How many units of one product."""
    return rng.choices([1, 2, 3], weights=[85, 12, 3])[0]


def pick_products(rng, products, weights, how_many):
    """Pick different products, favouring popular ones."""
    how_many = min(how_many, len(products))
    chosen = {}

    while len(chosen) < how_many:
        product_id, price = rng.choices(products, weights=weights)[0]
        chosen[product_id] = price

    return list(chosen.items())


def new_order_status(rng):
    """Status of a brand-new order. Refunds come later, as updates to old orders."""
    return rng.choices(["completed", "cancelled"], weights=[93, 7])[0]


def status_updated_at(status, created_at, rng):
    """Cancelled orders change a few minutes after they are placed."""
    if status == "cancelled":
        return created_at + timedelta(minutes=rng.randint(1, 30))

    return created_at
