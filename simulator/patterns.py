
BASE_ORDERS_PER_DAY = 120
WEEKEND_MULTIPLIER = 1.3
NOISE = 0.2

HOUR_WEIGHTS = [
    1, 1, 1, 1, 1, 2, 3, 4, 5, 6, 6, 7,
    8, 7, 6, 6, 6, 7, 8, 10, 11, 11, 8, 4
]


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
