import json
import logging

import pandas as pd

from src.config import RAW

log = logging.getLogger(__name__)

CSV_FILES = {
    "customers.csv": ["customer_id", "first_name", "last_name", "email", "phone", "city", "country", "signup_date"],
    "customers_update.csv": ["customer_id", "first_name", "last_name", "email", "phone", "city", "country", "signup_date", "updated_at"],
    "order_items.csv": ["order_id", "order_line", "product_id", "quantity", "unit_price", "discount"],
}
ORDER_COLUMNS = ["order_id", "customer_id", "order_date", "status", "payment_method"]


def run_validate():
    for name, columns in CSV_FILES.items():
        path = RAW / name
        if not path.exists():
            raise FileNotFoundError(f"missing raw file: {path}")
        df = pd.read_csv(path, dtype=str)
        missing = [c for c in columns if c not in df.columns]
        if missing:
            raise ValueError(f"{name} is missing columns: {missing}")
        if df.empty:
            raise ValueError(f"{name} is empty")
        log.info("%s ok: %s rows", name, len(df))

    orders_path = RAW / "orders.json"
    if not orders_path.exists():
        raise FileNotFoundError(f"missing raw file: {orders_path}")
    orders = pd.DataFrame(json.load(open(orders_path, encoding="utf-8")))
    missing = [c for c in ORDER_COLUMNS if c not in orders.columns]
    if missing:
        raise ValueError(f"orders.json is missing columns: {missing}")
    if orders.empty:
        raise ValueError("orders.json is empty")
    log.info("orders.json ok: %s rows", len(orders))

    products_path = RAW / "products.json"
    if not products_path.exists():
        raise FileNotFoundError(f"missing raw file: {products_path}")
    products = json.load(open(products_path, encoding="utf-8")).get("products", [])
    if not products:
        raise ValueError("products.json has no products")
    log.info("products.json ok: %s products", len(products))


"""for testing purposes    
    SQL_USER: sa
    SQL_PASSWORD: YourStrong@Passw0rd
    SQL_DATABASE: ecommerce_dw
    SQL_SERVER: host.docker.internal,1433
    PYTHONPATH: /opt/airflow/Team_project_data0
"""