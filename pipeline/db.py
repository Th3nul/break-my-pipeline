import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")


def get_connection(database):
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5433")),
        dbname=database,
        user=os.getenv("DB_USER", "dev"),
        password=os.environ["DB_PASSWORD"],
        connect_timeout=10,
    )


def get_source_connection():
    return get_connection(
        os.getenv("DB_NAME", "shop_app")
    )


def get_warehouse_connection():
    return get_connection(
        os.getenv("WAREHOUSE_DB_NAME", "warehouse")
    )
