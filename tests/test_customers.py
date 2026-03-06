"""
Test suite: Customer API
Covers: Create, Fetch, Input Validation
"""
import pytest
from data import (
    assert_customer_schema,
    assert_stripe_error,
    is_valid_email,
    is_valid_phone,
    VALID_CUSTOMER,
    CUSTOMER_MISSING_EMAIL,
    INVALID_CUSTOMERS,
)


@pytest.mark.customer
class TestCreateCustomer:

    def test_create_customer_returns_200(self, api):
        resp = api.customers.create(**VALID_CUSTOMER)
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"

    def test_create_customer_id_starts_with_cus(self, api):
        resp = api.customers.create(**VALID_CUSTOMER)
        customer = resp.json()
        assert customer["id"].startswith("cus_"), f"Bad ID format: {customer['id']}"

    def test_create_customer_schema(self, api):
        resp = api.customers.create(**VALID_CUSTOMER)
        assert_customer_schema(resp.json())

    def test_create_customer_email_format_valid(self, api):
        resp = api.customers.create(**VALID_CUSTOMER)
        customer = resp.json()
        assert is_valid_email(customer["email"]), f"Invalid email in response: {customer['email']}"

    def test_create_customer_phone_format_valid(self, api):
        resp = api.customers.create(**VALID_CUSTOMER)
        customer = resp.json()
        assert is_valid_phone(customer["phone"]), f"Invalid phone in response: {customer['phone']}"

    def test_create_customer_persists_name(self, api):
        resp = api.customers.create(**VALID_CUSTOMER)
        assert resp.json()["name"] == VALID_CUSTOMER["name"]

    def test_create_customer_missing_email_still_succeeds(self, api):
        """Stripe allows customers without email – we validate absence gracefully."""
        resp = api.customers.create(**CUSTOMER_MISSING_EMAIL)
        assert resp.status_code == 200
        assert resp.json().get("email") is None

    @pytest.mark.parametrize("payload,description", INVALID_CUSTOMERS)
    def test_create_customer_invalid_inputs_handled(self, api, payload, description):
        """Parametrized: malformed / empty payloads should not crash the client."""
        resp = api.customers.create(**payload)
        # Stripe either returns 200 (allows sparse customers) or a 4xx error – never 5xx
        assert resp.status_code != 500, (
            f"[{description}] Unexpected server error: {resp.text}"
        )


@pytest.mark.customer
class TestFetchCustomer:

    def test_fetch_existing_customer_returns_200(self, api, created_customer):
        cid = created_customer["id"]
        resp = api.customers.fetch(cid)
        assert resp.status_code == 200

    def test_fetch_customer_correct_id(self, api, created_customer):
        cid = created_customer["id"]
        resp = api.customers.fetch(cid)
        assert resp.json()["id"] == cid

    def test_fetch_customer_correct_email(self, api, created_customer):
        resp = api.customers.fetch(created_customer["id"])
        assert resp.json()["email"] == created_customer["email"]

    def test_fetch_customer_schema(self, api, created_customer):
        resp = api.customers.fetch(created_customer["id"])
        assert_customer_schema(resp.json())

    def test_fetch_non_existing_customer_returns_error(self, api):
        resp = api.customers.fetch("cus_nonexistent_00000")
        assert resp.status_code == 404
        assert_stripe_error(resp.json())

    def test_fetch_malformed_id_returns_error(self, api):
        resp = api.customers.fetch("not_a_real_id")
        assert resp.status_code in (400, 404)
        assert_stripe_error(resp.json())
