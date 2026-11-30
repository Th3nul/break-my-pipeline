
# Order Simulator Design

## Purpose

The order simulator generates realistic e-commerce order data for the Break My Pipeline project. It acts as the source of data for the pipeline, fault injector, and monitoring components.

## Simulator Behaviour

| Behaviour | Starting Value |
|---|---|
| Orders per day | About 120, with ±20% random variation |
| Weekends | 30% more orders |
| Time of day | Quiet overnight, small lunch bump, evening peak (19:00–22:00) |
| Status mix | 88% completed, 7% cancelled, 5% refunded |
| Refunds | Happen 1–7 days after the order by updating the existing order |
| Items per order | 1 (50%), 2 (30%), 3 (15%), 4 (5%) |
| Quantity per item | 1 (85%), 2 (12%), 3 (3%) |
| Product popularity | A few best-sellers receive most orders |
| Customers | About 30% of orders come from repeat customers |
| Price | `unit_price` copies the product's price at order time |

## Hourly Distribution

The simulator uses weighted random selection to generate realistic order times.

```python
HOUR_WEIGHTS = [
    1, 1, 1, 1, 1, 2, 3, 4,
    5, 6, 6, 7, 8, 7, 6, 6,
    6, 7, 8, 10, 11, 11, 8, 4
]
```

## Reproducibility

The simulator uses Python's `random.Random(seed)` to generate reproducible datasets.

Using the same seed and input parameters produces the same random selections and timestamps.

## Database Integration

The simulator uses the shared database connection helper in `simulator/db.py`.

Orders are inserted into the `orders` table, and their associated products and quantities are inserted into `order_items`.

Database operations are wrapped in a transaction to prevent partial inserts.

## Command-Line Interface

Example:

```bash
python simulator/simulate.py --date 2026-11-30 --orders 5 --seed 42
```

Available arguments:

- `--date`: Date for simulated orders.
- `--orders`: Number of orders to generate.
- `--seed`: Random seed for reproducibility.

## Planned Improvements

- Realistic daily order volume and hourly distribution.
- Repeat customer behaviour.
- Product popularity weighting.
- Order status distribution.
- Refund processing.
- Duplicate-run protection.
- 30-day historical backfill.
