import random
from datetime import datetime
from simulator.patterns import pick_products

from simulator.patterns import orders_for_day
from simulator.patterns import new_order_status, status_updated_at
from simulator.patterns import random_time
from simulator.patterns import basket_size, quantity

def test_weekday_order_count():
    day = datetime(2026, 12, 7)  # Monday
    rng = random.Random(42)

    result = orders_for_day(day, rng)

    assert 96 <= result <= 144


def test_weekend_order_count():
    day = datetime(2026, 12, 5)  # Saturday
    rng = random.Random(42)

    result = orders_for_day(day, rng)

    assert 125 <= result <= 187

def test_pick_products_returns_unique_products():
    rng = random.Random(42)

    products = [
        (1, 100.00),
        (2, 200.00),
        (3, 300.00),
        (4, 400.00)
    ]

    weights = [10, 5, 3, 1]

    result = pick_products(rng, products, weights, 3)

    product_ids = [product[0] for product in result]

    assert len(result) == 3
    assert len(product_ids) == len(set(product_ids))


def test_pick_products_does_not_exceed_available_products():
    rng = random.Random(42)

    products = [
        (1, 100.00),
        (2, 200.00)
    ]

    weights = [10, 5]

    result = pick_products(rng, products, weights, 5)

    assert len(result) == 2    


def test_new_order_status_is_valid():
    rng = random.Random(42)

    for _ in range(1000):
        status = new_order_status(rng)

        assert status in ["completed", "cancelled"]


def test_cancelled_order_updated_at():
    created_at = datetime(2026, 12, 6, 10, 0, 0)
    rng = random.Random(42)

    updated_at = status_updated_at("cancelled", created_at, rng)

    difference = (updated_at - created_at).total_seconds() / 60

    assert 1 <= difference <= 30


def test_completed_order_updated_at():
    created_at = datetime(2026, 12, 6, 10, 0, 0)
    rng = random.Random(42)

    updated_at = status_updated_at("completed", created_at, rng)

    assert updated_at == created_at

def test_random_time_stays_on_requested_day():
    day = datetime(2026, 12, 6)
    rng = random.Random(42)

    for _ in range(100):
        result = random_time(day, rng)

        assert result.date() == day.date()
        assert 0 <= result.hour <= 23
        assert 0 <= result.minute <= 59
        assert 0 <= result.second <= 59

def test_basket_size_is_valid():
    rng = random.Random(42)

    for _ in range(1000):
        result = basket_size(rng)

        assert result in [1, 2, 3, 4]


def test_quantity_is_valid():
    rng = random.Random(42)

    for _ in range(1000):
        result = quantity(rng)

        assert result in [1, 2, 3]        