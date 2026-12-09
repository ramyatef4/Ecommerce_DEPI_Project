"""Phone and country standardization for dim_customer.

Requires: 

normalize_country("egypt ")                  -> "Egypt"
normalize_phone("0101 234 5678", "Egypt")    -> "+201012345678"   (E.164)
normalize_phone("123", "Egypt")              -> None              (invalid -> send to rejected/quality report)
"""
import phonenumbers

COUNTRY_ALIASES = {
    "egypt": "Egypt", "eg": "Egypt",
    "saudi arabia": "Saudi Arabia", "ksa": "Saudi Arabia", "sa": "Saudi Arabia",
    "united arab emirates": "United Arab Emirates", "uae": "United Arab Emirates", "ae": "United Arab Emirates",
    "germany": "Germany", "de": "Germany",
    "united states": "United States", "usa": "United States", "us": "United States",
}
REGION = {"Egypt": "EG", "Saudi Arabia": "SA", "United Arab Emirates": "AE", "Germany": "DE", "United States": "US"}


def normalize_country(value):
    if value is None:
        return None
    return COUNTRY_ALIASES.get(str(value).strip().lower())


def normalize_phone(raw, country):
    """Return a VALID number in E.164 format, or None if it is empty/unparseable/invalid."""
    country = normalize_country(country)
    if not raw or not str(raw).strip() or country is None:
        return None
    raw = str(raw).strip()
    if raw.startswith("00"):          # "0020..." == "+20..." (the US dials out with 011, so handle it here)
        raw = "+" + raw[2:]
    try:
        num = phonenumbers.parse(raw, REGION[country])
    except phonenumbers.NumberParseException:
        return None
    if not phonenumbers.is_valid_number(num):
        return None
    return phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.E164)
