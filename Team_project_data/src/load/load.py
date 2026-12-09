import urllib.parse

import pandas as pd
from sqlalchemy import create_engine

from src.config import CLEAN, DIM_DATE_FILE, SQL, SQL_DATABASE, SQL_PASSWORD, SQL_SERVER, SQL_USER

staging_tables = {
    "customers": ("customers_cleaned.csv",
                  ["customer_id", "first_name", "last_name", "email", "phone", "city", "country", "signup_date"]),
    "customer_updates": ("customers_update_clean.csv",
                         ["customer_id", "first_name", "last_name", "email", "phone", "city", "country", "signup_date", "updated_at"]),
    "products": ("products_clean.csv",
                 ["product_id", "title", "category", "brand", "price"]),
    "Orders": ("orders_clean.csv",
               ["order_id", "customer_id", "order_date", "status", "payment_method"]),
    "Order_items": ("order_items_clean.csv",
                    ["order_id", "order_line", "product_id", "quantity", "unit_price", "discount", "total_amount"]),
}

dim_date_columns = ["date_key", "full_date", "day_of_month", "month_num", "month_name",
                    "quarter_num", "year_num", "weekday_name", "is_weekend"]


def get_engine(database=SQL_DATABASE):
    params = urllib.parse.quote_plus(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=" + SQL_SERVER + ";DATABASE=" + database + ";UID=" + SQL_USER + ";PWD=" + SQL_PASSWORD + ";"
        "Encrypt=no;TrustServerCertificate=yes"
    )
    return create_engine("mssql+pyodbc:///?odbc_connect=" + params, fast_executemany=True)


def create_database():
    engine = get_engine("master")
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.exec_driver_sql("IF DB_ID('" + SQL_DATABASE + "') IS NULL CREATE DATABASE [" + SQL_DATABASE + "]")
        print("database", SQL_DATABASE, "is ready")
    engine.dispose()


def run_sql_file(engine, file):
    text = (SQL / file).read_text(encoding="utf-8")
    statements = [s.strip() for s in text.split(";") if s.strip()]
    with engine.begin() as conn:
        for statement in statements:
            result = conn.exec_driver_sql(statement)
            print(file, "| rows affected:", result.rowcount)


def build_dim_date():
    df = pd.read_csv(DIM_DATE_FILE, dtype=str)
    df = df.rename(columns={"month_number": "month_num", "quarter_number": "quarter_num", "year_number": "year_num"})
    df["full_date"] = pd.to_datetime(df["full_date"], format="%Y-%m-%d")
    df["day_of_month"] = df["full_date"].dt.day
    df["month_name"] = df["full_date"].dt.month_name()
    df["weekday_name"] = df["full_date"].dt.day_name()
    df["is_weekend"] = (df["full_date"].dt.dayofweek >= 5).astype(int)
    for column in ["date_key", "month_num", "quarter_num", "year_num"]:
        df[column] = df[column].astype(int)
    return df[dim_date_columns]


def load_dim_date(engine):
    with engine.connect() as conn:
        rows = conn.exec_driver_sql("SELECT COUNT(*) FROM star_schema.dim_date").scalar()
    if rows > 0:
        print("star_schema.dim_date already has", rows, "rows")
        return
    df = build_dim_date()
    df.to_sql("dim_date", engine, schema="star_schema", if_exists="append", index=False)
    print("star_schema.dim_date loaded:", len(df), "rows")


def run_load():
    create_database()
    engine = get_engine()

    run_sql_file(engine, "00_setup.sql")
    load_dim_date(engine)

    with engine.begin() as conn:
        for table in staging_tables:
            conn.exec_driver_sql("TRUNCATE TABLE staging." + table)
            print("staging." + table, "emptied")

    for table, (file, columns) in staging_tables.items():
        df = pd.read_csv(CLEAN / file, dtype=str)
        df = df[columns]
        df.to_sql(table, engine, schema="staging", if_exists="append", index=False)
        print("staging." + table, "loaded:", len(df), "rows")

    run_sql_file(engine, "load_dw.sql")
