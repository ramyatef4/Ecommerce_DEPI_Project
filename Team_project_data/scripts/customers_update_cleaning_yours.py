import pandas as pd
import phonenumbers
from pathlib import Path

COUNTRIES = {"egypt": "Egypt", "eg": "Egypt",
             "saudi arabia": "Saudi Arabia", "ksa": "Saudi Arabia",
             "united arab emirates": "United Arab Emirates", "uae": "United Arab Emirates",
             "germany": "Germany", "de": "Germany",
             "united states": "United States", "usa": "United States", "us": "United States"}
REGION = {"Egypt": "EG", "Saudi Arabia": "SA", "United Arab Emirates": "AE",
          "Germany": "DE", "United States": "US"}
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y/%m/%d",
                "%d %B %Y", "%b %d, %Y", "%d-%b-%y", "%Y%m%d"]

def clean_phone(raw, country):
    if pd.isna(raw) or not str(raw).strip() or country not in REGION:
        return None
    raw = str(raw).strip()
    if raw.startswith("00"):
        raw = "+" + raw[2:]
    try:
        num = phonenumbers.parse(raw, REGION[country])
    except phonenumbers.NumberParseException:
        return None
    if not phonenumbers.is_valid_number(num):
        return None
    return phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.E164)


def parse_dates(col):
    text = col.astype("string").str.strip()
    out = pd.to_datetime(text, format=DATE_FORMATS[0], errors="coerce")
    for fmt in DATE_FORMATS[1:]:
        out = out.fillna(pd.to_datetime(text, format=fmt, errors="coerce"))
    return out


df = pd.read_csv("data/raw/customers_update.csv", dtype=str)        
customers = pd.read_csv("data/clean/customers_cleaned.csv", dtype=str)  

rows_before = len(df)
dropped_data = []

df["first_name"] = df["first_name"].str.strip().str.title()
df["last_name"] = df["last_name"].str.strip().str.title()
df["email"] = df["email"].str.strip().str.lower()
df["city"] = df["city"].str.strip()
df["country"] = df["country"].str.strip().str.lower().map(COUNTRIES)

country_index = df[df["country"].isnull()].index
for i in country_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "unknown country"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

df["phone_raw"] = df["phone"]
df["phone"] = [clean_phone(p, c) for p, c in zip(df["phone_raw"], df["country"])]

phone_index = df[df["phone"].isnull()].index
for i in phone_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "missing/invalid phone"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

for column in ["email", "city"]:
    missing_index = df[df[column].isnull()].index
    for i in missing_index:
        row = df.loc[i].copy()
        row["drop_reason"] = "missing " + column
        dropped_data.append(row)
        df = df.drop(i, axis=0)

df["signup_date"] = parse_dates(df["signup_date"])
df["updated_at"] = parse_dates(df["updated_at"])
date_index = df[df["signup_date"].isna() | df["updated_at"].isna()].index
for i in date_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "missing/invalid date"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

df = df.sort_values("updated_at")
dup_index = df[df.duplicated("customer_id", keep="last")].index
for i in dup_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "older update of the same customer"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

customer_index = df[~df["customer_id"].isin(customers["customer_id"])].index
for i in customer_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "customer_id not in customers_cleaned"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

current_city = customers.set_index("customer_id")["city"]
nochange_index = df[df["customer_id"].map(current_city) == df["city"]].index
for i in nochange_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "same city as current"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

df = df.drop(columns="phone_raw")
dropped_data = pd.DataFrame(dropped_data)

print(dropped_data["drop_reason"].value_counts())
print("rows before:", rows_before, "| kept:", len(df), "| dropped:", len(dropped_data))
print(df)

Path("data/clean").mkdir(parents=True, exist_ok=True)
df.to_csv("data/clean/customers_update_clean.csv", index=False, date_format="%Y-%m-%d")
dropped_data.to_csv("data/clean/dropped_customers_update.csv", index=False)
