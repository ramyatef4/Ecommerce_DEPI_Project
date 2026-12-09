from pathlib import Path

import pandas as pd
import datetime as dt
import phonenumbers                    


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


df = pd.read_csv("data/raw/customers.csv", dtype=str)   

dropped_data = []                                       


dup_index = df[df.duplicated("customer_id")].index
for i in dup_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "duplicate customer_id"        
    dropped_data.append(row)
    df = df.drop(i, axis=0)

df["country"] = df["country"].str.strip().str.lower().map(COUNTRIES)


email = df["email"].isnull()
email_index = df[email].index
for i in email_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "missing email"
    dropped_data.append(row)
    df = df.drop(i, axis=0)


country_index = df[df["country"].isnull()].index
for i in country_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "unknown country"
    dropped_data.append(row)
    df = df.drop(i, axis=0)


df["phone_raw"] = df["phone"]
df["phone"] = [clean_phone(p, c) for p, c in zip(df["phone_raw"], df["country"])]

#dropping rows where phone number is null and adding dropped rows to the dropped dataframe
ph_no = df["phone_raw"].isnull()
ph_no = ph_no.loc[ph_no == True].index
for i in ph_no:
    row = df.loc[i].copy()
    row["drop_reason"] = "missing phone"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

# A phone that is still empty after cleaning is invalid, and we drop by row index.
invalid_phone = []
invalid_index = df[df["phone"].isnull()].index
for i in invalid_index:
    invalid_phone.append(df.loc[i, "phone_raw"])
    row = df.loc[i].copy()
    row["drop_reason"] = "invalid phone" 
    dropped_data.append(row)
    df = df.drop(i, axis=0)
print(invalid_phone)

#dropping rows where city is null and adding dropped rows to the dropped dataframe
city = df["city"].isnull()
city = city.loc[city == True].index
for i in city:
    row = df.loc[i].copy()
    row["drop_reason"] = "missing city"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

#unifiyng the dropped data into a single format
df['signup_date'] = parse_dates(df['signup_date'])
date_index = df[df['signup_date'].isna()].index
for i in date_index:
    row = df.loc[i].copy()
    row["drop_reason"] = "missing/invalid signup_date"
    dropped_data.append(row)
    df = df.drop(i, axis=0)

df = df.drop(columns="phone_raw")  
dropped_data = pd.DataFrame(dropped_data)
dropped_data_indeices = []
dropped_data_indeices.append(dropped_data.index)

Path("data/clean").mkdir(parents=True, exist_ok=True)

df.to_csv("data/clean/customers_cleaned.csv", index=False)
dropped_data.to_csv("data/clean/dropped_customers.csv", index=False)

cleaned_customers_data = pd.read_csv("data/clean/customers_cleaned.csv", dtype=str)
print(cleaned_customers_data)