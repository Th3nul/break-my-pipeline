
import random
from datetime import datetime
from unittest.mock import Mock, patch

from simulator.simulate import (
    build_orders,
    already_simulated,
    choose_refunds,
    apply_refunds,
    log_run,
)


def test_build_orders_generates_valid_orders():
    day = datetime(2026, 12, 6)
    rng = random.Random(42)

    customers = [1, 2, 3]
    customer_weights = [10, 5, 2]

    products = [
        (1, 100.00),
        (2, 200.00),
        (3, 300.00)
    ]
    product_weights = [10, 5, 2]

    orders = build_orders(
        day, rng, 10, customers, customer_weights,
        products, product_weights
    )

    assert len(orders) == 10

    for order in orders:
        assert order["customer_id"] in customers
        assert order["created_at"].date() == day.date()
        assert order["status"] in ["completed", "cancelled"]
        assert order["updated_at"] >= order["created_at"]
        assert len(order["items"]) >= 1

        for product_id, quantity, price in order["items"]:
            assert product_id in [1, 2, 3]
            assert quantity in [1, 2, 3]
            assert price > 0


def test_build_orders_are_sorted_by_creation_time():
    day = datetime(2026, 12, 6)
    rng = random.Random(42)

    customers = [1, 2, 3]
    customer_weights = [10, 5, 2]
    products = [(1, 100.00), (2, 200.00)]
    product_weights = [10, 5]

    orders = build_orders(
        day, rng, 20, customers, customer_weights,
        products, product_weights
    )

    timestamps = [order["created_at"] for order in orders]

    assert timestamps == sorted(timestamps)


def test_already_simulated_returns_true():
    cur = Mock()
    cur.fetchone.return_value = (1,)
    day = datetime(2026, 12, 6)

    result = already_simulated(cur, day)

    assert result is True
    cur.execute.assert_called_once()


def test_already_simulated_returns_false():
    cur = Mock()
    cur.fetchone.return_value = None
    day = datetime(2026, 12, 6)

    result = already_simulated(cur, day)

    assert result is False
    cur.execute.assert_called_once()


def test_choose_refunds_returns_empty_when_probability_fails():
    cur = Mock()
    cur.fetchall.return_value = [(101,), (102,)]

    rng = Mock()
    rng.random.return_value = 0.5

    day = datetime(2026, 12, 6)
    refunds = choose_refunds(cur, day, rng)

    assert refunds == []
    assert rng.random.call_count == 2


def test_choose_refunds_selects_eligible_orders():
    cur = Mock()
    cur.fetchall.return_value = [(101,), (102,)]

    rng = Mock()
    rng.random.return_value = 0.001
    rng.choices.return_value = [12]
    rng.randint.return_value = 30

    day = datetime(2026, 12, 6)
    refunds = choose_refunds(cur, day, rng)

    assert len(refunds) == 2
    assert [order_id for order_id, timestamp in refunds] == [101, 102]

    for order_id, timestamp in refunds:
        assert timestamp.date() == day.date()
        assert timestamp.hour == 12
        assert timestamp.minute == 30
        assert timestamp.second == 30


def test_apply_refunds_does_nothing_when_empty():
    cur = Mock()

    with patch("simulator.simulate.execute_values") as mock_execute:
        apply_refunds(cur, [])

    mock_execute.assert_not_called()


def test_apply_refunds_updates_orders():
    cur = Mock()
    refunds = [
        (101, datetime(2026, 12, 6, 12, 30)),
        (102, datetime(2026, 12, 6, 14, 45))
    ]

    with patch("simulator.simulate.execute_values") as mock_execute:
        apply_refunds(cur, refunds)

    mock_execute.assert_called_once()


def test_log_run_executes_insert():
    cur = Mock()
    day = datetime(2026, 12, 6)

    log_run(
        cur,
        day,
        orders_created=120,
        refunds_applied=2,
        seed=42
    )

    cur.execute.assert_called_once()

    query, params = cur.execute.call_args.args

    assert "INSERT INTO ops.simulator_runs" in query
    assert "ON CONFLICT" in query
    assert params == (day.date(), 120, 2, 42)
