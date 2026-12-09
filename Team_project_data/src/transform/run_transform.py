import logging
import os
import runpy
import sys

from src.config import BASE, CLEAN, SCRIPTS

log = logging.getLogger(__name__)

STEPS = [
    ("customer_data_cleaning.py", "customers_cleaned.csv"),
    ("orders_data_cleaning.py", "orders_clean.csv"),
    ("order_items_cleaning.py", "order_items_clean.csv"),
    ("customers_update_cleaning_yours.py", "customers_update_clean.csv"),
    ("products_to_table.py", "products_clean.csv"),
]

def run_transform():
    CLEAN.mkdir(parents=True, exist_ok=True)
    old_dir = os.getcwd()
    old_argv = sys.argv
    os.chdir(BASE)
    try:
        for script, output in STEPS:
            script_path = SCRIPTS / script
            if not script_path.exists():
                raise FileNotFoundError(f"cleaning script not found: {script_path}")
            output_path = CLEAN / output
            if output_path.exists():
                output_path.unlink()
            log.info("running %s", script)
            sys.argv = [str(script_path)]
            runpy.run_path(str(script_path), run_name="__main__")
            if not output_path.exists():
                raise RuntimeError(f"{script} finished but did not write {output_path}")
            log.info("%s written", output)
    finally:
        os.chdir(old_dir)
        sys.argv = old_argv
