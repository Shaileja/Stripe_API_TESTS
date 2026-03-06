"""
Test suite: PaymentIntent API
Covers: Create, Confirm, Capture, Fetch, Status Transitions, Negative Cases
"""
import pytest
from data import (
    assert_payment_intent_schema,
    assert_status,
    assert_stripe_error,
    is_valid_iso_currency,
    VALID_PAYMENT_INTENT,
    PAYMENT_INTENT_INVALID_CURRENCY,
    TEST_PM_SUCCESS,
    TEST_PM_DECLINE,
    TEST_PM_INSUFFICIENT,
    INVALID_CURRENCIES,
)


@pytest.mark.payment_intent
class TestCreatePaymentIntent:

    def test_create_payment_intent_returns_200(self, api):
        resp = api.payment_intents.create(**VALID_PAYMENT_INTENT)
        assert resp.status_code == 200, resp.text

    def test_create_payment_intent_schema(self, api):
        resp = api.payment_intents.create(**VALID_PAYMENT_INTENT)
        assert_payment_intent_schema(resp.json())

    def test_create_payment_intent_initial_status(self, api):
        resp = api.payment_intents.create(**VALID_PAYMENT_INTENT)
        pi = resp.json()
        assert pi["status"] in ("requires_payment_method", "requires_confirmation"), (
            f"Unexpected initial status: {pi['status']}"
        )

    def test_create_payment_intent_amount_is_integer(self, api):
        resp = api.payment_intents.create(**VALID_PAYMENT_INTENT)
        assert isinstance(resp.json()["amount"], int)

    def test_create_payment_intent_currency_iso3(self, api):
        resp = api.payment_intents.create(**VALID_PAYMENT_INTENT)
        assert is_valid_iso_currency(resp.json()["currency"])

    def test_create_payment_intent_preserves_amount(self, api):
        resp = api.payment_intents.create(**VALID_PAYMENT_INTENT)
        assert resp.json()["amount"] == VALID_PAYMENT_INTENT["amount"]

    @pytest.mark.parametrize("bad_currency", INVALID_CURRENCIES)
    def test_create_payment_intent_invalid_currency_returns_error(self, api, bad_currency):
        resp = api.payment_intents.create(
            amount=1000,
            currency=bad_currency,
            **{"payment_method_types[]": "card"},
        )
        assert resp.status_code in (400, 402), (
            f"Expected 4xx for currency '{bad_currency}', got {resp.status_code}"
        )
        assert_stripe_error(resp.json())


@pytest.mark.payment_intent
class TestConfirmPaymentIntent:

    def test_confirm_with_valid_test_card_succeeds(self, api, payment_intent):
        pi_id = payment_intent["id"]
        resp = api.payment_intents.confirm(pi_id, payment_method=TEST_PM_SUCCESS)
        assert resp.status_code == 200, resp.text

    def test_confirm_status_transitions(self, api, payment_intent):
        pi_id = payment_intent["id"]
        resp = api.payment_intents.confirm(pi_id, payment_method=TEST_PM_SUCCESS)
        pi = resp.json()
        assert pi["status"] in ("succeeded", "requires_capture"), (
            f"Unexpected post-confirm status: {pi['status']}"
        )

    @pytest.mark.slow
    def test_confirm_with_decline_card_returns_error(self, api, payment_intent):
        pi_id = payment_intent["id"]
        resp = api.payment_intents.confirm(pi_id, payment_method=TEST_PM_DECLINE)
        # Stripe returns 402 for card errors
        assert resp.status_code in (400, 402), resp.text
        assert_stripe_error(resp.json())

    @pytest.mark.slow
    def test_confirm_with_insufficient_funds_returns_error(self, api, payment_intent):
        pi_id = payment_intent["id"]
        resp = api.payment_intents.confirm(pi_id, payment_method=TEST_PM_INSUFFICIENT)
        assert resp.status_code in (400, 402), resp.text
        assert_stripe_error(resp.json())

    def test_confirm_without_payment_method_returns_error(self, api, payment_intent):
        """Confirm without providing a payment_method should fail."""
        pi_id = payment_intent["id"]
        resp = api.payment_intents.confirm(pi_id)
        assert resp.status_code in (400, 402), resp.text
        assert_stripe_error(resp.json())


@pytest.mark.payment_intent
class TestCapturePaymentIntent:

    @pytest.mark.slow
    def test_capture_manual_intent_succeeds(self, api, manual_capture_intent):
        pi_id = manual_capture_intent["id"]
        assert manual_capture_intent["status"] == "requires_capture"
        resp = api.payment_intents.capture(pi_id)
        assert resp.status_code == 200, resp.text
        assert_status(resp.json(), "succeeded")

    @pytest.mark.slow
    def test_capture_amount_matches_authorized(self, api, manual_capture_intent):
        pi_id = manual_capture_intent["id"]
        original_amount = manual_capture_intent["amount"]
        resp = api.payment_intents.capture(pi_id)
        assert resp.json()["amount_received"] == original_amount

    @pytest.mark.slow
    def test_capture_auto_capture_intent_returns_error(self, api, confirmed_payment_intent):
        """Trying to capture a PI with capture_method=automatic should fail."""
        pi_id = confirmed_payment_intent["id"]
        resp = api.payment_intents.capture(pi_id)
        # Already captured (status=succeeded) → invalid_request_error
        assert resp.status_code in (400, 402), resp.text
        assert_stripe_error(resp.json())

    @pytest.mark.slow
    def test_capture_amount_greater_than_authorized_returns_error(self, api, manual_capture_intent):
        """Attempting to capture more than the authorized amount must fail."""
        pi_id = manual_capture_intent["id"]
        over_amount = manual_capture_intent["amount"] + 9999
        resp = api.payment_intents.capture(pi_id, amount_to_capture=over_amount)
        assert resp.status_code in (400, 402), resp.text
        assert_stripe_error(resp.json())


@pytest.mark.payment_intent
class TestFetchPaymentIntent:

    def test_fetch_existing_payment_intent_returns_200(self, api, payment_intent):
        resp = api.payment_intents.fetch(payment_intent["id"])
        assert resp.status_code == 200

    def test_fetch_payment_intent_schema(self, api, payment_intent):
        resp = api.payment_intents.fetch(payment_intent["id"])
        assert_payment_intent_schema(resp.json())

    def test_fetch_payment_intent_id_matches(self, api, payment_intent):
        resp = api.payment_intents.fetch(payment_intent["id"])
        assert resp.json()["id"] == payment_intent["id"]

    def test_fetch_confirmed_intent_shows_correct_status(self, api, confirmed_payment_intent):
        resp = api.payment_intents.fetch(confirmed_payment_intent["id"])
        pi = resp.json()
        assert pi["status"] in ("succeeded", "requires_capture")

    def test_fetch_captured_intent_has_amount_received(self, api, manual_capture_intent):
        pi_id = manual_capture_intent["id"]
        api.payment_intents.capture(pi_id)
        resp = api.payment_intents.fetch(pi_id)
        assert resp.json()["amount_received"] == manual_capture_intent["amount"]

    def test_fetch_payment_intent_has_timestamps(self, api, payment_intent):
        resp = api.payment_intents.fetch(payment_intent["id"])
        pi = resp.json()
        assert "created" in pi
        assert isinstance(pi["created"], int)

    def test_fetch_nonexistent_payment_intent_returns_error(self, api):
        resp = api.payment_intents.fetch("pi_nonexistent_00000")
        assert resp.status_code == 404
        assert_stripe_error(resp.json())

    def test_status_transition_created_to_confirmed(self, api, payment_intent):
        """Verify status changes from requires_payment_method → confirmed state."""
        pi_id = payment_intent["id"]
        initial = api.payment_intents.fetch(pi_id).json()
        assert initial["status"] == "requires_payment_method"

        api.payment_intents.confirm(pi_id, payment_method=TEST_PM_SUCCESS)

        final = api.payment_intents.fetch(pi_id).json()
        assert final["status"] in ("succeeded", "requires_capture")
