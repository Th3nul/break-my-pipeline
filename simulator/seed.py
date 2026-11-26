import os
import random

import psycopg2
from dotenv import load_dotenv
from faker import Faker

load_dotenv()  # reads the .env file in the repo root
fake = Faker()

conn = psycopg2.connect(
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5433")),
    dbname=os.getenv("DB_NAME", "shop_app"),
    user=os.getenv("DB_USER", "dev"),
    password=os.getenv("DB_PASSWORD", "dev"),
)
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