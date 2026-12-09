import logging

from sqlalchemy import text

from src.load.load import get_engine

log = logging.getLogger(__name__)

CHECKS = {
    "duplicate fact lines": """
        SELECT COUNT(*) FROM (
            SELECT order_id, order_line FROM star_schema.Fact_table
            GROUP BY order_id, order_line HAVING COUNT(*) > 1) x""",
    "customers with more than one current version": """
        SELECT COUNT(*) FROM (
            SELECT customer_id FROM star_schema.dim_customer
            WHERE is_current = 1 GROUP BY customer_id HAVING COUNT(*) > 1) x""",
    "total_amount does not match quantity*price*discount": """
        SELECT COUNT(*) FROM star_schema.Fact_table
        WHERE ABS(total_amount - quantity * unit_price * (1 - discount / 100.0)) > 0.01""",
    "nulls or non-positive values in the fact": """
        SELECT COUNT(*) FROM star_schema.Fact_table
        WHERE date_key IS NULL OR customer_key IS NULL OR product_key IS NULL
           OR quantity <= 0 OR unit_price <= 0""",
    "fact dates missing from dim_date": """
        SELECT COUNT(*) FROM star_schema.Fact_table f
        LEFT JOIN star_schema.dim_date d ON d.date_key = f.date_key
        WHERE d.date_key IS NULL""",
    "staged order lines without a fact row": """
        SELECT COUNT(*) FROM staging.Order_items i
        LEFT JOIN star_schema.Fact_table f ON f.order_id = i.order_id AND f.order_line = i.order_line
        WHERE f.sales_key IS NULL""",
}


def run_quality():
    engine = get_engine()
    failed = []
    with engine.connect() as conn:
        for name, query in CHECKS.items():
            bad = conn.execute(text(query)).scalar()
            if bad:
                log.error("FAILED: %s -> %s", name, bad)
                failed.append(f"{name}: {bad}")
            else:
                log.info("passed: %s", name)
    if failed:
        raise ValueError("quality checks failed: " + "; ".join(failed))
