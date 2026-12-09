import json
import logging

import requests

from src.config import RAW

log = logging.getLogger(__name__)

PRODUCTS_URL = "https://dummyjson.com/products?limit=0"


def run_extract():
    RAW.mkdir(parents=True, exist_ok=True)
    target = RAW / "products.json"
    try:
        response = requests.get(PRODUCTS_URL, timeout=30)
        response.raise_for_status()
        data = response.json()
        with open(target, "w", encoding="utf-8") as f:
            json.dump(data, f)
        log.info("products downloaded from the API: %s", len(data["products"]))
    except Exception as error:
        if target.exists():
            log.warning("API failed (%s), using the existing products.json", error)
        else:
            raise
