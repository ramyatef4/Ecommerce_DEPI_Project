import pandas as pd
import json
from pathlib import Path


DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y/%m/%d",
                "%d %B %Y", "%b %d, %Y", "%d-%b-%y", "%Y%m%d"]
VALID_STATUS = ["delivered", "shipped", "processing", "cancelled", "returned"]


def parse_dates(col):
    text = col.astype("string").str.strip()
    out = pd.to_datetime(text, format=DATE_FORMATS[0], errors="coerce")
    for fmt in DATE_FORMATS[1:]:
        out = out.fillna(pd.to_datetime(text, format=fmt, errors="coerce"))
    return out


df = pd.DataFrame(json.load(open("data/raw/orders.json")))    
customers = pd.read_csv("data/clean/customers_cleaned.csv", dtype=str)   
items = pd.read_csv("data/raw/order_items.csv", dtype=str)      
products = pd.DataFrame(json.load(open("data/raw/products.json"))["products"])

rows_before = len(df)
dropped_data = []

dup_index = df[df.duplicated("order_id")].index
for i in dup_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "duplicate order_id"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

df["status"] = df["status"].str.strip().str.lower()
df["payment_method"] = df["payment_method"].str.strip().str.lower()

status = df[~df["status"].isin(VALID_STATUS)].index
for i in status:
    row = df.loc[i].copy()
    row["drop_reason"] = "unknown status"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

df["order_date"] = parse_dates(df["order_date"])
date_index = df[df["order_date"].isna()].index
for i in date_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "missing/invalid order_date"
    dropped_data.append(row)
    df = df.drop(i, axis=0)


customer_ids = customers["customer_id"].drop_duplicates()
customer_index = df[~df["customer_id"].isin(customer_ids)].index
for i in customer_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "customer_id not in customers_cleaned"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

items = items.drop_duplicates(["order_id", "order_line"])
valid_items = items[items["product_id"].astype(int).isin(products["id"]) & (pd.to_numeric(items["quantity"]) > 0)]
item_index = df[~df["order_id"].isin(valid_items["order_id"])].index
for i in item_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "no valid order item"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

dropped_data = pd.DataFrame(dropped_data)

print(dropped_data["drop_reason"].value_counts())
print("rows before:", rows_before, "| kept:", len(df), "| dropped:", len(dropped_data))
print(df)

Path("data/clean").mkdir(parents=True, exist_ok=True)
df.to_csv("data/clean/orders_clean.csv", index=False, date_format="%Y-%m-%d")
dropped_data.to_csv("data/clean/dropped_orders.csv", index=False)