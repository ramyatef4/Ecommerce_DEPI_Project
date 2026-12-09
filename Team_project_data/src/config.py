import os
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
CLEAN = BASE / "data" / "clean"
DIM_DATE_FILE = BASE / "data" / "dim_date.csv"
SQL = BASE / "sql"
SCRIPTS = BASE / "scripts"

SQL_SERVER = os.environ.get("SQL_SERVER", "host.docker.internal,1433")
SQL_DATABASE = os.environ.get("SQL_DATABASE", "ecommerce_dw")
SQL_USER = os.environ.get("SQL_USER", "sa")
SQL_PASSWORD = os.environ.get("SQL_PASSWORD", "")
