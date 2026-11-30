
import random

from faker import Faker
from db import get_connection

fake = Faker()

conn = get_connection()
cur = conn.cursor()

cur.execute("SELECT COUNT(*) FROM customers")
if cur.fetchone()[0] > 0:
    cur.close()
    conn.close()
    raise SystemExit("Database already seeded. Nothing to do.")

categories = ["Electronics", "Books", "Home", "Fashion", "Beauty"]

for _ in range(200):
    cur.execute(
        "INSERT INTO customers (full_name, email, country) VALUES (%s, %s, %s)",
        (fake.name(), fake.unique.email(), fake.country()),
    )

for _ in range(50):
    cur.execute(
        "INSERT INTO products (name, category, price) VALUES (%s, %s, %s)",
        (fake.catch_phrase(), random.choice(categories), round(random.uniform(5, 300), 2)),
    )

conn.commit()
cur.close()
conn.close()
print("Successfully generated 200 customers and 50 products")
