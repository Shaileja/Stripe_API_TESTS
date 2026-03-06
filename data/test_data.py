"""
Static test payloads and factory helpers.
Import these in tests to keep assertion logic separate from data.
"""

# ── Customer payloads ─────────────────────────────────────────────────────────

VALID_CUSTOMER = {
    "name": "Jane Doe",
    "email": "jane.doe@example.com",
    "phone": "+14155550100",
}

CUSTOMER_MISSING_EMAIL = {
    "name": "No Email User",
    "phone": "+14155550100",
}

# ── PaymentIntent payloads ────────────────────────────────────────────────────

VALID_PAYMENT_INTENT = {
    "amount": 2000,          # $20.00 USD in minor units
    "currency": "usd",
    "payment_method_types[]": "card",
    "receipt_email": "payer@example.com",
}

PAYMENT_INTENT_INVALID_CURRENCY = {
    "amount": 1000,
    "currency": "XYZ",       # Invalid ISO code accepted by Stripe → error
    "payment_method_types[]": "card",
}

PAYMENT_INTENT_MANUAL_CAPTURE = {
    "amount": 5000,
    "currency": "usd",
    "payment_method_types[]": "card",
    "capture_method": "manual",
}

# ── Stripe test payment methods ───────────────────────────────────────────────
# https://stripe.com/docs/testing#cards

TEST_PM_SUCCESS = "pm_card_visa"
TEST_PM_DECLINE = "pm_card_chargeDeclined"
TEST_PM_INSUFFICIENT = "pm_card_chargeDeclinedInsufficientFunds"

# ── Parametrized invalid input sets ──────────────────────────────────────────

INVALID_CUSTOMERS = [
    ({}, "missing all fields"),
    ({"name": "X"}, "name only"),
    ({"email": "not-an-email"}, "malformed email"),
]

INVALID_CURRENCIES = ["XX", "USDD", "123", ""]
