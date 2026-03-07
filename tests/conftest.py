"""
Shared PyTest fixtures.
All fixtures that hit the real Stripe API are session-scoped to minimise
network round-trips and API credit consumption.
"""
import sys
import os
import pytest
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Ensure project root is on the path regardless of how pytest is invoked
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from client import StripeAPI
from data import VALID_CUSTOMER, VALID_PAYMENT_INTENT, PAYMENT_INTENT_MANUAL_CAPTURE, TEST_PM_SUCCESS


@pytest.fixture(scope="session")
def api() -> StripeAPI:
    """Single StripeAPI client shared across the whole test session."""
    return StripeAPI()


@pytest.fixture(scope="session")
def created_customer(api):
    """Create one customer at session start and share it for read-only tests."""
    response = api.customers.create(**VALID_CUSTOMER)
    assert response.status_code == 200, f"Customer creation failed: {response.text}"
    return response.json()


@pytest.fixture(scope="function")
def new_customer(api):
    """Fresh customer per test – use when the test mutates customer state."""
    response = api.customers.create(**VALID_CUSTOMER)
    assert response.status_code == 200, f"Customer creation failed: {response.text}"
    return response.json()


@pytest.fixture(scope="function")
def payment_intent(api):
    """Create a fresh PaymentIntent in requires_payment_method state."""
    response = api.payment_intents.create(**VALID_PAYMENT_INTENT)
    assert response.status_code == 200, f"PI creation failed: {response.text}"
    return response.json()


@pytest.fixture(scope="function")
def confirmed_payment_intent(api, payment_intent):
    """Return a PaymentIntent that has been confirmed with a test card."""
    pi_id = payment_intent["id"]
    confirm_resp = api.payment_intents.confirm(pi_id, payment_method=TEST_PM_SUCCESS)
    assert confirm_resp.status_code == 200, f"PI confirm failed: {confirm_resp.text}"
    return confirm_resp.json()


@pytest.fixture(scope="function")
def manual_capture_intent(api):
    """PaymentIntent with manual capture_method, confirmed and ready to capture."""
    create_resp = api.payment_intents.create(**PAYMENT_INTENT_MANUAL_CAPTURE)
    assert create_resp.status_code == 200
    pi = create_resp.json()
    confirm_resp = api.payment_intents.confirm(pi["id"], payment_method=TEST_PM_SUCCESS)
    assert confirm_resp.status_code == 200
    return confirm_resp.json()
