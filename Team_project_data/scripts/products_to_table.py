import json
import sys
from pathlib import Path

import pandas as pd

source = sys.argv[1] if len(sys.argv) > 1 else "data/raw/products.json"

with open(source, encoding="utf-8") as f:
    raw = json.load(f)

df = pd.DataFrame(raw["products"])

df = df[["id", "title", "category", "brand", "price"]]
df = df.rename(columns={"id": "product_id"})

df["title"] = df["title"].str.strip()
df["category"] = df["category"].str.strip().str.lower()
df["brand"] = df["brand"].str.strip()
df["price"] = pd.to_numeric(df["price"], errors="coerce").round(2)

df = df.drop_duplicates("product_id")
df = df[df["price"] > 0]
df = df.sort_values("product_id").reset_index(drop=True)

print("rows:", len(df))
print("missing brand:", int(df["brand"].isna().sum()))
print("categories:", df["category"].nunique())
print(df.head())

Path("data/clean").mkdir(parents=True, exist_ok=True)
df.to_csv("data/clean/products_clean.csv", index=False)

# from sqlalchemy import create_engine, text
# import urllib
# params = urllib.parse.quote_plus("DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost,1433;DATABASE=ecommerce_dw;UID=sa;PWD=YOUR_PASSWORD;TrustServerCertificate=yes")
# engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}", fast_executemany=True)
# with engine.begin() as conn:
#     conn.execute(text("TRUNCATE TABLE staging.products"))
# df.to_sql("products", engine, schema="staging", if_exists="append", index=False)
