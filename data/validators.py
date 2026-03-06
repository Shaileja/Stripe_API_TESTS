"""
Data validation utilities.
All validators raise AssertionError on failure so they integrate cleanly with pytest.
"""
import re
from typing import Any


# ── Field validators ──────────────────────────────────────────────────────────

def is_valid_email(email: str) -> bool:
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return bool(re.match(pattern, email))


def is_valid_phone(phone: str) -> bool:
    """Accepts E.164 (+1234567890) or common formats."""
    pattern = r"^\+?[1-9]\d{6,14}$"
    cleaned = re.sub(r"[\s\-\(\)]", "", phone)
    return bool(re.match(pattern, cleaned))


def is_valid_iso_currency(currency: str) -> bool:
    return bool(re.match(r"^[a-zA-Z]{3}$", currency))


# ── Schema validators ─────────────────────────────────────────────────────────

def assert_schema(obj: dict, required_fields: list[str]) -> None:
    missing = [f for f in required_fields if f not in obj]
    assert not missing, f"Schema violation – missing fields: {missing}"


def assert_customer_schema(customer: dict) -> None:
    assert_schema(customer, ["id", "object", "email", "created"])
    assert customer["object"] == "customer", f"Expected object=customer, got {customer['object']}"
    assert customer["id"].startswith("cus_"), f"Customer ID must start with 'cus_', got: {customer['id']}"


def assert_payment_intent_schema(pi: dict) -> None:
    assert_schema(pi, ["id", "object", "amount", "currency", "status", "created"])
    assert pi["object"] == "payment_intent"
    assert pi["id"].startswith("pi_"), f"PaymentIntent ID must start with 'pi_', got: {pi['id']}"
    assert isinstance(pi["amount"], int), "Amount must be an integer (minor units)"
    assert is_valid_iso_currency(pi["currency"]), f"Invalid ISO currency: {pi['currency']}"


def assert_status(pi: dict, expected: str) -> None:
    assert pi["status"] == expected, (
        f"Expected status '{expected}', got '{pi['status']}'"
    )


def assert_stripe_error(response_json: dict, expected_type: str = None) -> None:
    assert "error" in response_json, "Expected Stripe error envelope, got none"
    if expected_type:
        actual = response_json["error"].get("type", "")
        assert actual == expected_type, f"Expected error type '{expected_type}', got '{actual}'"
