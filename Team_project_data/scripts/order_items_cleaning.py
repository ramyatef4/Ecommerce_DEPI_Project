import pandas as pd
import json
from pathlib import Path

df = pd.read_csv("data/raw/order_items.csv", dtype=str)           # dtype=str: read as text, convert on purpose below
products = pd.DataFrame(json.load(open("data/raw/products.json"))["products"])
orders = pd.read_csv("data/clean/orders_clean.csv", dtype=str)    # the orders that survived orders cleaning

rows_before = len(df)
dropped_data = []


dup_index = df[df.duplicated(["order_id", "order_line"])].index
for i in dup_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "duplicate order line"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

order_index = df[~df["order_id"].isin(orders["order_id"])].index
for i in order_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "order not in orders_clean"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
df["discount"] = pd.to_numeric(df["discount"], errors="coerce")
df["product_id"] = pd.to_numeric(df["product_id"], errors="coerce")


quantity_index = df[~(df["quantity"] > 0)].index
for i in quantity_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "quantity missing/zero/negative"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

product_index = df[~df["product_id"].isin(products["id"])].index
for i in product_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "product_id not in products"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

discount_index = df[~df["discount"].between(0, 100)].index
for i in discount_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "discount missing or outside 0-100"
    dropped_data.append(row)
    df = df.drop(i, axis=0)


price_of = products.set_index("id")["price"]
missing_price = df["unit_price"].isna()
recovered = int(missing_price.sum())
df.loc[missing_price, "unit_price"] = df.loc[missing_price, "product_id"].map(price_of)


price_index = df[~(df["unit_price"] > 0)].index
for i in price_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "unit_price missing/zero after recovery"
    dropped_data.append(row)
    df = df.drop(i, axis=0)


df["product_id"] = df["product_id"].astype(int)
df["order_line"] = df["order_line"].astype(int)
df["quantity"] = df["quantity"].astype(int)
df["total_amount"] = (df["quantity"] * df["unit_price"] * (1 - df["discount"] / 100)).round(2)

dropped_data = pd.DataFrame(dropped_data)

print(dropped_data["drop_reason"].value_counts())
print("rows before:", rows_before, "| kept:", len(df), "| dropped:", len(dropped_data), "| unit_price recovered:", recovered)
print(df)

Path("data/clean").mkdir(parents=True, exist_ok=True)
df.to_csv("data/clean/order_items_clean.csv", index=False)
dropped_data.to_csv("data/clean/dropped_order_items.csv", index=False)
