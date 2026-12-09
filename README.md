# E-Commerce Data Integration & Analytics Pipeline

An ETL pipeline that collects e-commerce data from an API and from files, cleans it with Python and Pandas, and loads it into a SQL Server star schema. Apache Airflow runs the whole flow with retries, logging and data-quality checks.

DEPI graduation project.

**Team:** Ramy Atef Samuel, Mohamed Mamdouh

## Architecture

```mermaid
flowchart LR
    API["DummyJSON API<br/>products"] --> E
    FILES["Generated files<br/>customers, updates,<br/>orders, order items"] --> E
    E["extract"] --> V["validate"] --> T["transform"] --> L["load"] --> Q["quality_check"]
    L --> DW[("SQL Server<br/>ecommerce_dw")]
```

**Stack:** Python, Pandas, phonenumbers, SQLAlchemy/pyodbc, SQL Server, Apache Airflow 3 (Docker), DBeaver.

## Data

Products come from the DummyJSON API. Customers, customer updates, orders and order items are generated files with injected problems (duplicates, missing values, mixed phone and date formats, orphan keys, invalid quantities).

## Cleaning

Each script writes a clean file and a `dropped_*.csv` report with the reason for every removed row.

- **Customers:** duplicates, missing email or city, unknown country, invalid phone (E.164 check), invalid date
- **Orders:** duplicates, unknown status, invalid date, unknown customer, no valid item
- **Order items:** duplicate lines, unknown order or product, bad quantity or discount, missing price recovered from the product, `total_amount` calculated
- **Customer updates:** latest update per customer, only real city changes
- **Products:** five columns, trimmed text, valid prices

## Data warehouse

- **Staging:** five landing tables, emptied on every run
- **Star schema:** `dim_date`, `dim_customer`, `dim_product` and `Fact_table` (one row per order line)
- **SCD Type 2** on `dim_customer`: a city change closes the old row and opens a new one; each order links to the customer version valid on its date
- **Idempotent loads:** inserts use `WHERE NOT EXISTS`, and the fact table is unique on (`order_id`, `order_line`)
- **Views:** `vw_monthly_sales`, `vw_top_products`, `vw_sales_by_country`

## Airflow DAG

`ecommerce_pipeline` runs daily with 2 retries (1-minute delay).

| Task | Does |
|---|---|
| extract | downloads the products from the API |
| validate | checks the raw files exist and have the expected columns |
| transform | runs the cleaning scripts in order |
| load | creates the database and tables if missing, loads `dim_date`, staging, dimensions and the fact table |
| quality_check | runs 6 checks (duplicates, one current customer version, total amount, nulls, dates, lost rows) and fails on any problem |

## How to run

1. Put the raw files in `Team_project_data/data/raw`.
2. In `docker-compose.yaml`, set `PYTHONPATH`, `SQL_SERVER`, `SQL_DATABASE`, `SQL_USER` and `SQL_PASSWORD` (keep the real password out of Git).
3. Run `docker compose build` and `docker compose up -d`.
4. Open `http://localhost:8080` (airflow / airflow) and trigger `ecommerce_pipeline`.

## Notes

- Slash, dash and dot dates are read day-first.
- Orders of customers dropped in cleaning are dropped too.
- `dim_date` covers 2023 to 2027; weekends are Saturday and Sunday.
- The connection uses `Encrypt=no` because the database is a local container.
